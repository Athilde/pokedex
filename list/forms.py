from django import forms
from django.db import transaction

from .models import Pokemon, Team, TeamMember


class BattleSetupForm(forms.Form):
    player_team = forms.ModelChoiceField(
        queryset=Team.objects.none(),
        label="Votre équipe",
    )
    ai_mode = forms.ChoiceField(
        choices=(
            ("existing", "Choisir une équipe IA existante"),
            ("random", "Créer une équipe IA aléatoire"),
        ),
        label="Équipe adverse",
    )
    ai_team = forms.ModelChoiceField(
        queryset=Team.objects.none(),
        required=False,
        label="Équipe IA",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["player_team"].queryset = Team.objects.filter(is_ai=False)
        self.fields["ai_team"].queryset = Team.objects.filter(is_ai=True)

    def clean(self):
        cleaned_data = super().clean()
        if (
            cleaned_data.get("ai_mode") == "existing"
            and not cleaned_data.get("ai_team")
        ):
            self.add_error("ai_team", "Choisissez une équipe IA.")
        return cleaned_data


class TwoPlayerBattleSetupForm(forms.Form):
    team_one = forms.ModelChoiceField(
        queryset=Team.objects.none(),
        label="Équipe du joueur 1",
    )
    team_two = forms.ModelChoiceField(
        queryset=Team.objects.none(),
        label="Équipe du joueur 2",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        teams = Team.objects.filter(is_ai=False)
        self.fields["team_one"].queryset = teams
        self.fields["team_two"].queryset = teams


class TeamForm(forms.Form):
    name = forms.CharField(label="Nom de l’équipe", max_length=100)
    owner_name = forms.CharField(
        label="Nom du propriétaire",
        max_length=100,
        initial="Joueur",
    )

    pokemon_1 = forms.IntegerField(
        label="Pokémon 1 — numéro Pokédex",
        min_value=1,
        max_value=251,
        widget=forms.NumberInput(attrs={"placeholder": "1 à 251"}),
    )
    pokemon_2 = forms.IntegerField(
        label="Pokémon 2 — numéro Pokédex",
        min_value=1,
        max_value=251,
        widget=forms.NumberInput(attrs={"placeholder": "1 à 251"}),
    )
    pokemon_3 = forms.IntegerField(
        label="Pokémon 3 — numéro Pokédex",
        min_value=1,
        max_value=251,
        widget=forms.NumberInput(attrs={"placeholder": "1 à 251"}),
    )
    pokemon_4 = forms.IntegerField(
        label="Pokémon 4 — numéro Pokédex",
        min_value=1,
        max_value=251,
        widget=forms.NumberInput(attrs={"placeholder": "1 à 251"}),
    )
    pokemon_5 = forms.IntegerField(
        label="Pokémon 5 — numéro Pokédex",
        min_value=1,
        max_value=251,
        widget=forms.NumberInput(attrs={"placeholder": "1 à 251"}),
    )

    # Initializes the form and fills it with existing team data when editing.
    def __init__(self, *args, team=None, **kwargs):
        self.team = team
        super().__init__(*args, **kwargs)

        if team and not self.is_bound:
            members = list(team.members.order_by("position"))
            self.initial["name"] = team.name
            self.initial["owner_name"] = team.owner_name
            for member in members:
                self.initial[f"pokemon_{member.position}"] = (
                    member.pokemon.pokedex_id
                )

    # Validates that selected Pokémon are imported and do not appear twice.
    def clean(self):
        cleaned_data = super().clean()
        selected_ids = []
        for position in range(1, 6):
            pokemon_id = cleaned_data.get(f"pokemon_{position}")
            if pokemon_id:
                selected_ids.append(pokemon_id)

        imported_ids = set(
            Pokemon.objects.filter(pokedex_id__in=selected_ids)
            .exclude(name="")
            .values_list("pokedex_id", flat=True)
        )

        # Reject duplicates and Pokémon that have not been imported yet.
        for position in range(1, 6):
            field_name = f"pokemon_{position}"
            pokedex_id = cleaned_data.get(field_name)
            if not pokedex_id:
                continue
            if selected_ids.count(pokedex_id) > 1:
                self.add_error(
                    field_name,
                    "Un Pokémon ne peut apparaître qu’une seule fois.",
                )
            elif pokedex_id not in imported_ids:
                self.add_error(
                    field_name,
                    "Ce Pokémon n’est pas encore importé. "
                    "Lancez « python manage.py import_pokemon ».",
                )

        return cleaned_data

    # Saves the team and its five members as one database transaction.
    @transaction.atomic
    def save(self):
        if not self.is_valid():
            raise ValueError("The team form must be valid before saving.")

        team = self.team or Team()
        team.name = self.cleaned_data["name"]
        team.owner_name = self.cleaned_data["owner_name"]
        team.save()

        team.members.all().delete()
        for position in range(1, 6):
            pokedex_id = self.cleaned_data[f"pokemon_{position}"]
            pokemon = Pokemon.objects.get(pokedex_id=pokedex_id)
            TeamMember.objects.create(
                team=team,
                pokemon=pokemon,
                position=position,
            )

        return team
