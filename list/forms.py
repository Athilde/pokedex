from django import forms
from django.db import transaction

from .models import Pokemon, Team, TeamMember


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

    def clean(self):
        cleaned_data = super().clean()
        selected_ids = [
            cleaned_data.get(f"pokemon_{position}")
            for position in range(1, 6)
        ]
        selected_ids = [pokemon_id for pokemon_id in selected_ids if pokemon_id]

        if len(selected_ids) != len(set(selected_ids)):
            for position in range(1, 6):
                field_name = f"pokemon_{position}"
                pokemon_id = cleaned_data.get(field_name)
                if pokemon_id and selected_ids.count(pokemon_id) > 1:
                    self.add_error(
                        field_name,
                        "Un Pokémon ne peut apparaître qu’une seule fois.",
                    )

        return cleaned_data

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
            pokemon, _ = Pokemon.objects.get_or_create(pokedex_id=pokedex_id)
            TeamMember.objects.create(
                team=team,
                pokemon=pokemon,
                position=position,
            )

        return team
