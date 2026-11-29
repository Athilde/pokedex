from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from unittest.mock import Mock, patch

from .models import Pokemon, Team, TeamMember


class TeamMemberTests(TestCase):
    def setUp(self):
        self.team = Team.objects.create(name="Test team")
        self.first_pokemon = Pokemon.objects.create(pokedex_id=1)
        self.second_pokemon = Pokemon.objects.create(pokedex_id=2)

    def test_team_rejects_duplicate_pokemon(self):
        TeamMember.objects.create(
            team=self.team,
            pokemon=self.first_pokemon,
            position=1,
        )

        with self.assertRaises(ValidationError):
            TeamMember.objects.create(
                team=self.team,
                pokemon=self.first_pokemon,
                position=2,
            )

    def test_team_rejects_occupied_position(self):
        TeamMember.objects.create(
            team=self.team,
            pokemon=self.first_pokemon,
            position=1,
        )

        with self.assertRaises(ValidationError):
            TeamMember.objects.create(
                team=self.team,
                pokemon=self.second_pokemon,
                position=1,
            )

    def test_battle_requires_exactly_five_members(self):
        with self.assertRaises(ValidationError):
            self.team.get_members_for_battle()

        pokedex_ids = [
            self.first_pokemon.pokedex_id,
            self.second_pokemon.pokedex_id,
            3,
            4,
            5,
        ]
        for position, pokedex_id in enumerate(pokedex_ids, start=1):
            pokemon, _ = Pokemon.objects.get_or_create(pokedex_id=pokedex_id)
            TeamMember.objects.create(
                team=self.team,
                pokemon=pokemon,
                position=position,
            )

        members = self.team.get_members_for_battle()
        self.assertEqual(len(members), 5)
        self.assertEqual(
            [member.position for member in members],
            [1, 2, 3, 4, 5],
        )


class TeamViewsTests(TestCase):
    def setUp(self):
        for pokedex_id in range(1, 7):
            Pokemon.objects.create(
                pokedex_id=pokedex_id,
                name=f"pokemon-{pokedex_id}",
            )

    def team_data(self, **overrides):
        data = {
            "name": "Équipe test",
            "owner_name": "Joueur",
            "pokemon_1": 1,
            "pokemon_2": 2,
            "pokemon_3": 3,
            "pokemon_4": 4,
            "pokemon_5": 5,
        }
        data.update(overrides)
        return data

    def test_create_and_list_team_cards(self):
        response = self.client.post(
            "/teams/create/",
            self.team_data(),
        )

        self.assertRedirects(response, "/teams/")
        team = Team.objects.get(name="Équipe test")
        self.assertEqual(team.members.count(), 5)

        response = self.client.get("/teams/")
        self.assertContains(response, "Équipe test")
        self.assertContains(response, "Pokemon-1")

    def test_create_rejects_duplicate_pokemon(self):
        response = self.client.post(
            "/teams/create/",
            self.team_data(pokemon_2=1),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Team.objects.count(), 0)
        self.assertContains(response, "Un Pokémon ne peut apparaître qu’une seule fois.")

    def test_edit_replaces_team_members(self):
        team = Team.objects.create(name="Ancienne équipe")
        for position, pokedex_id in enumerate(range(1, 6), start=1):
            pokemon = Pokemon.objects.get(pokedex_id=pokedex_id)
            TeamMember.objects.create(
                team=team,
                pokemon=pokemon,
                position=position,
            )

        response = self.client.post(
            f"/teams/{team.pk}/edit/",
            self.team_data(name="Nouvelle équipe", pokemon_1=6),
        )

        self.assertRedirects(response, "/teams/")
        team.refresh_from_db()
        self.assertEqual(team.name, "Nouvelle équipe")
        self.assertEqual(
            list(
                team.members.order_by("position").values_list(
                    "pokemon__pokedex_id", flat=True
                )
            ),
            [6, 2, 3, 4, 5],
        )

    def test_delete_requires_confirmation_then_removes_team(self):
        team = Team.objects.create(name="À supprimer")

        response = self.client.get(f"/teams/{team.pk}/delete/")
        self.assertContains(response, "Confirmer la suppression")
        self.assertTrue(Team.objects.filter(pk=team.pk).exists())

        response = self.client.post(f"/teams/{team.pk}/delete/")
        self.assertRedirects(response, "/teams/")
        self.assertFalse(Team.objects.filter(pk=team.pk).exists())


class PokemonStorageTests(TestCase):
    def test_listing_search_and_detail_use_stored_data(self):
        Pokemon.objects.create(
            pokedex_id=1,
            name="bulbasaur",
            image_url="https://example.com/bulbasaur.png",
            types=["grass", "poison"],
            height=7,
            weight=69,
            stats={"hp": 45},
            cry_url="https://example.com/bulbasaur.ogg",
        )

        response = self.client.get("/")
        self.assertContains(response, "bulbasaur")
        self.assertContains(response, "https://example.com/bulbasaur.png")

        response = self.client.get("/search/?q=BULBASÁUR")
        self.assertContains(response, "bulbasaur")

        response = self.client.get("/pokemon/bulbasaur/")
        self.assertContains(response, "Grass")
        self.assertContains(response, "0.7 m")
        self.assertContains(response, "6.9 kg")
        self.assertContains(response, "https://example.com/bulbasaur.ogg")


class ImportPokemonCommandTests(TestCase):
    @patch("list.management.commands.import_pokemon.requests.get")
    def test_import_command_updates_pokemon_without_replacing_primary_key(
        self,
        mock_get,
    ):
        existing = Pokemon.objects.create(pokedex_id=1)
        response = Mock()
        response.json.return_value = {
            "name": "bulbasaur",
            "sprites": {
                "front_default": "https://example.com/bulbasaur.png",
                "other": {
                    "official-artwork": {
                        "front_default": "https://example.com/artwork.png"
                    }
                },
            },
            "types": [{"type": {"name": "grass"}}],
            "height": 7,
            "weight": 69,
            "stats": [
                {"stat": {"name": "hp"}, "base_stat": 45},
            ],
            "cries": {"latest": "https://example.com/bulbasaur.ogg"},
        }
        mock_get.return_value = response

        call_command("import_pokemon", limit=1)

        existing.refresh_from_db()
        self.assertEqual(existing.name, "bulbasaur")
        self.assertEqual(existing.image_url, "https://example.com/artwork.png")
        self.assertEqual(existing.types, ["grass"])
        self.assertEqual(existing.stats, {"hp": 45})
        self.assertEqual(existing.cry_url, "https://example.com/bulbasaur.ogg")
        mock_get.assert_called_once_with(
            "https://pokeapi.co/api/v2/pokemon/1/",
            timeout=15,
        )
