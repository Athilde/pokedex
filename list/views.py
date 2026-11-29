import unicodedata

from django.core.paginator import Paginator
from django.db.models import Prefetch
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import TeamForm
from .models import Pokemon, Team, TeamMember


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
    teams = Team.objects.prefetch_related(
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
    team = get_object_or_404(Team, pk=team_id)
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
    team = get_object_or_404(Team, pk=team_id)
    if request.method == "POST":
        team.delete()
        return redirect("team_list")

    return render(request, "list/team_confirm_delete.html", {"team": team})
