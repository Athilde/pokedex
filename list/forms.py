from django import forms
from django.db import transaction

from .models import Pokemon, Team, TeamMember


class BattleSetupForm(forms.Form):
    playerTeam = forms.ModelChoiceField(
        queryset=Team.objects.none(),
        label="Votre équipe",
    )
    aiMode = forms.ChoiceField(
        choices=(
            ("existing", "Choisir une équipe IA existante"),
            ("random", "Créer une équipe IA aléatoire"),
        ),
        label="Équipe adverse",
    )
    aiTeam = forms.ModelChoiceField(
        queryset=Team.objects.none(),
        required=False,
        label="Équipe IA",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["playerTeam"].queryset = Team.objects.filter(is_ai=False)
        self.fields["aiTeam"].queryset = Team.objects.filter(is_ai=True)

    def clean(self):
        cleanedData = super().clean()
        if (
            cleanedData.get("aiMode") == "existing"
            and not cleanedData.get("aiTeam")
        ):
            self.add_error("aiTeam", "Choisissez une équipe IA.")
        return cleanedData


class TwoPlayerBattleSetupForm(forms.Form):
    teamOne = forms.ModelChoiceField(
        queryset=Team.objects.none(),
        label="Équipe du joueur 1",
    )
    teamTwo = forms.ModelChoiceField(
        queryset=Team.objects.none(),
        label="Équipe du joueur 2",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        teams = Team.objects.filter(is_ai=False)
        self.fields["teamOne"].queryset = teams
        self.fields["teamTwo"].queryset = teams


class TeamForm(forms.Form):
    name = forms.CharField(label="Nom de l’équipe", max_length=100)
    ownerName = forms.CharField(
        label="Nom du propriétaire",
        max_length=100,
        initial="Joueur",
    )

    pokemon1 = forms.IntegerField(
        label="Pokémon 1 — numéro Pokédex",
        min_value=1,
        max_value=251,
        widget=forms.NumberInput(attrs={"placeholder": "1 à 251"}),
    )
    pokemon2 = forms.IntegerField(
        label="Pokémon 2 — numéro Pokédex",
        min_value=1,
        max_value=251,
        widget=forms.NumberInput(attrs={"placeholder": "1 à 251"}),
    )
    pokemon3 = forms.IntegerField(
        label="Pokémon 3 — numéro Pokédex",
        min_value=1,
        max_value=251,
        widget=forms.NumberInput(attrs={"placeholder": "1 à 251"}),
    )
    pokemon4 = forms.IntegerField(
        label="Pokémon 4 — numéro Pokédex",
        min_value=1,
        max_value=251,
        widget=forms.NumberInput(attrs={"placeholder": "1 à 251"}),
    )
    pokemon5 = forms.IntegerField(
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
            self.initial["ownerName"] = team.owner_name
            for member in members:
                self.initial[f"pokemon{member.position}"] = (
                    member.pokemon.pokedex_id
                )

    # Validates that selected Pokémon are imported and do not appear twice.
    def clean(self):
        cleanedData = super().clean()
        selectedIds = []
        for position in range(1, 6):
            pokemonId = cleanedData.get(f"pokemon{position}")
            if pokemonId:
                selectedIds.append(pokemonId)

        importedIds = set(
            Pokemon.objects.filter(pokedex_id__in=selectedIds)
            .exclude(name="")
            .values_list("pokedex_id", flat=True)
        )

        # Reject duplicates and Pokémon that have not been imported yet.
        for position in range(1, 6):
            fieldName = f"pokemon{position}"
            pokemonId = cleanedData.get(fieldName)
            if not pokemonId:
                continue
            if selectedIds.count(pokemonId) > 1:
                self.add_error(
                    fieldName,
                    "Un Pokémon ne peut apparaître qu’une seule fois.",
                )
            elif pokemonId not in importedIds:
                self.add_error(
                    fieldName,
                    "Ce Pokémon n’est pas encore importé. "
                )

        return cleanedData

    # Saves the team and its five members as one database transaction.
    @transaction.atomic
    def save(self):
        if not self.is_valid():
            raise ValueError("The team form must be valid before saving.")

        team = self.team or Team()
        team.name = self.cleaned_data["name"]
        team.owner_name = self.cleaned_data["ownerName"]
        team.save()

        team.members.all().delete()
        for position in range(1, 6):
            pokemonId = self.cleaned_data[f"pokemon{position}"]
            pokemon = Pokemon.objects.get(pokedex_id=pokemonId)
            TeamMember.objects.create(
                team=team,
                pokemon=pokemon,
                position=position,
            )

        return team
