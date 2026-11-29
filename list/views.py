import unicodedata

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Prefetch
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .battleEngine import createRandomAiTeam, performTurn, startBattle
from .forms import BattleSetupForm, TeamForm, TwoPlayerBattleSetupForm
from .models import Battle, BattlePokemon, BattleTurn, Pokemon, Team, TeamMember


# Removes accents and normalizes text for case-insensitive name searches.
# @param text: Text to normalize.
# @return The normalized text.
def normalizeText(text):
    normalizedText = unicodedata.normalize("NFD", text.casefold())
    return "".join(
        character
        for character in normalizedText
        if unicodedata.category(character) != "Mn"
    )


# Displays stored Pokémon in pages with a configurable size.
def pokemonList(request, perPage=20):
    pokemon = Pokemon.objects.order_by("pokedex_id")
    page = Paginator(pokemon, perPage).get_page(request.GET.get("page"))
    return render(request, "list/index.html", {"page": page})


# Searches stored Pokémon by partial name or Pokédex number.
def searchPokemon(request):
    query = request.GET.get("q", "").strip()
    pokemon = Pokemon.objects.order_by("pokedex_id")

    if query.isdigit():
        results = pokemon.filter(pokedex_id=int(query))
    else:
        normalizedQuery = normalizeText(query)
        results = [
            item for item in pokemon
            if normalizedQuery in normalizeText(item.name)
        ]

    return render(
        request,
        "list/index.html",
        {
            "pokemon_list": results,
            "query": query,
            "has_pokemon": Pokemon.objects.exists(),
        },
    )

# Displays a Pokémon's stored details, found by name or Pokédex number.
def pokemonDetail(request, identifier):
    if identifier.isdigit():
        pokemon = get_object_or_404(Pokemon, pokedex_id=int(identifier))
    else:
        normalizedIdentifier = normalizeText(identifier)
        pokemon = next(
            (
                item for item in Pokemon.objects.all()
                if normalizeText(item.name) == normalizedIdentifier
            ),
            None,
        )
        if pokemon is None:
            raise Http404("Pokémon introuvable")

    pokemonId = pokemon.pokedex_id

    return render(
        request,
        "list/detail.html",
        {
            "pokemon": pokemon,
            "stats": pokemon.stats,
            "image": pokemon.image_url,
            "height": pokemon.height / 10 if pokemon.height is not None else None,
            "weight": pokemon.weight / 10 if pokemon.weight is not None else None,
            "previousPokemonId": pokemonId - 1 if pokemonId > 1 else None,
            "nextPokemonId": pokemonId + 1 if pokemonId < 251 else None,
        },
    )


# Displays saved teams as cards with their ordered Pokémon.
def teamList(request):
    members = TeamMember.objects.select_related("pokemon").order_by("position")
    teams = Team.objects.filter(is_ai=False).prefetch_related(
        Prefetch("members", queryset=members)
    ).order_by("-created_at")
    return render(request, "list/teams.html", {"teams": teams})


# Creates a team containing five distinct Pokédex numbers.
def teamCreate(request):
    form = TeamForm(
        request.POST if request.method == "POST" else None
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("team_list")

    return render(
        request,
        "list/team_form.html",
        {"form": form, "page_title": "Créer une équipe"},
    )


# Updates a team's name, owner, and ordered Pokémon.
def teamEdit(request, team_id):
    team = get_object_or_404(Team, pk=team_id, is_ai=False)
    form = TeamForm(
        request.POST if request.method == "POST" else None,
        team=team,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("team_list")

    return render(
        request,
        "list/team_form.html",
        {"form": form, "page_title": "Modifier l’équipe", "team": team},
    )


# Confirms deletion before removing a team and its members.
def teamDelete(request, team_id):
    team = get_object_or_404(Team, pk=team_id, is_ai=False)
    if request.method == "POST":
        team.delete()
        return redirect("team_list")

    return render(request, "list/team_confirm_delete.html", {"team": team})


# Selects the player's team and an existing or randomly generated AI team.
def battleCreate(request):
    form = BattleSetupForm(
        request.POST if request.method == "POST" else None
    )
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                aiTeam = (
                    createRandomAiTeam()
                    if form.cleaned_data["ai_mode"] == "random"
                    else form.cleaned_data["ai_team"]
                )
                battle = startBattle(
                    form.cleaned_data["player_team"],
                    aiTeam,
                )
        except ValidationError as error:
            form.add_error(None, "; ".join(error.messages))
        else:
            return redirect("battle_detail", battle_id=battle.pk)

    return render(
        request,
        "list/battle_setup.html",
        {
            "form": form,
            "hasPlayerTeams": form.fields["player_team"].queryset.exists(),
            "hasAiTeams": form.fields["ai_team"].queryset.exists(),
        },
    )


# Creates a battle between two player-owned teams.
def twoPlayerBattleCreate(request):
    form = TwoPlayerBattleSetupForm(
        request.POST if request.method == "POST" else None
    )
    if request.method == "POST" and form.is_valid():
        try:
            battle = startBattle(
                form.cleaned_data["team_one"],
                form.cleaned_data["team_two"],
            )
        except ValidationError as error:
            form.add_error(None, "; ".join(error.messages))
        else:
            return redirect("battle_detail", battle_id=battle.pk)

    return render(
        request,
        "list/battle_two_player_setup.html",
        {
            "form": form,
            "hasTeams": form.fields["team_one"].queryset.count() >= 2,
        },
    )


# Displays both rosters, current HP, and the latest attack result.
def battleDetail(request, battle_id):
    battle = get_object_or_404(
        Battle.objects.select_related(
            "team_one", "team_two", "winner"
        ).prefetch_related(
            Prefetch(
                "fighters",
                queryset=BattlePokemon.objects.select_related("pokemon").order_by(
                    "side", "position"
                ),
            ),
        ),
        pk=battle_id,
    )
    fighters = list(battle.fighters.all())
    teamOneFighters = [fighter for fighter in fighters if fighter.side == 1]
    teamTwoFighters = [fighter for fighter in fighters if fighter.side == 2]

    for fighters in (teamOneFighters, teamTwoFighters):
        activeFighter = next(
            (fighter for fighter in fighters if fighter.current_hp > 0),
            None,
        )
        for fighter in fighters:
            fighter.is_active = fighter is activeFighter

    lastTurn = battle.turns.select_related(
        "attacker__pokemon", "defender__pokemon"
    ).order_by("-turn_number").first()

    return render(
        request,
        "list/battle_detail.html",
        {
            "battle": battle,
            "teamOneFighters": teamOneFighters,
            "teamTwoFighters": teamTwoFighters,
            "lastTurn": lastTurn,
            "canPlay": (
                battle.status == "in_progress"
                and (
                    not battle.team_two.is_ai
                    or battle.current_side == 1
                )
            ),
        },
    )


# Executes the current player's turn and lets the AI answer when appropriate.
@require_POST
def battleTurn(request, battle_id):
    battle = get_object_or_404(
        Battle.objects.select_related("team_two"),
        pk=battle_id,
    )
    if battle.status != "in_progress" or (
        battle.team_two.is_ai and battle.current_side != 1
    ):
        messages.error(request, "Ce n’est pas à vous de jouer.")
        return redirect("battle_detail", battle_id=battle.pk)

    try:
        with transaction.atomic():
            performTurn(battle.pk)
            if battle.team_two.is_ai:
                battle.refresh_from_db()
                if battle.status == "in_progress" and battle.current_side == 2:
                    performTurn(battle.pk)
    except ValidationError as error:
        messages.error(request, "; ".join(error.messages))

    return redirect("battle_detail", battle_id=battle.pk)
