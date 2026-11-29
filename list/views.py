import unicodedata

import requests
from django.core.paginator import Paginator
from django.http import Http404
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render

from .forms import TeamForm
from .models import Team, TeamMember


API_URL = "https://pokeapi.co/api/v2/pokemon"


# Fetches a specified number of Pokémon from PokeAPI.
# @param limit: Number of Pokémon to fetch (251 by default).
# @return A list of Pokémon with their names and detail URLs.
def getPokemonList(limit=251):
    response = requests.get(f"{API_URL}?limit={limit}&offset=0", timeout=10)
    response.raise_for_status()
    pokemonList = response.json()["results"]

    for pokemon in pokemonList:
        pokemonId = pokemon["url"].rstrip("/").split("/")[-1]
        pokemon["image"] = (
            "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
            f"sprites/pokemon/other/official-artwork/{pokemonId}.png"
        )

    return pokemonList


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


# Displays Pokémon in pages with a configurable size.
# @param request: The Django HTTP request.
# @param perPage: Number of Pokémon per page (20 by default).
# @return The HTML page, or a 503 error if PokeAPI is unavailable.
def pokemonList(request, perPage=20):
    try:
        pokemon = getPokemonList()
    except requests.RequestException:
        return render(request, "list/error.html", status=503)

    page = Paginator(pokemon, perPage).get_page(request.GET.get("page"))
    return render(request, "list/index.html", {"page": page})

# Searches for Pokémon by partial name or Pokédex number.
# @param request: Django HTTP request
# @return The results page, or a 503 error if PokeAPI is unavailable.
def searchPokemon(request):
    query = request.GET.get("q", "").strip()

    try:
        pokemon = getPokemonList()
    except requests.RequestException:
        return render(request, "list/error.html", status=503)

    # Contains numbers
    if query.isdigit():
        number = int(query)
        if 1 <= number <= len(pokemon):
            results = [pokemon[number - 1]]
        else:
            results = []
    else: # Contains names
        normalizedQuery = normalizeText(query)
        results = [
            item for item in pokemon
            if normalizedQuery in normalizeText(item["name"])
        ]

    return render(
        request,
        "list/index.html",
        {"pokemon_list": results, "query": query},
    )

# Displays a Pokémon's detailed information from PokeAPI.
# @param request: The Django HTTP request.
# @param identifier: The Pokémon's name or number.
# @return The Pokémon detail page, a 404 error if the Pokémon is not found,
# or a 503 error if PokeAPI is unavailable.
def pokemonDetail(request, identifier):
    try:
        response = requests.get(f"{API_URL}/{identifier.lower()}/", timeout=10)
        if response.status_code == 404:
            raise Http404("Pokémon introuvable")

        response.raise_for_status() # Check status error
        pokemon = response.json()
    except requests.RequestException:
        return render(request, "list/error.html", status=503) # 503 : inaccessible

    stats = {}
    for entry in pokemon["stats"]:
        name = entry["stat"]["name"].replace("-", "_") # common name
        value = entry["base_stat"]
        stats[name] = value

    sprites = pokemon["sprites"]
    officialArtwork = sprites.get("other", {}).get("official-artwork", {})
    image = officialArtwork.get("front_default") or sprites.get("front_default")
    pokemonId = pokemon["id"]

    return render(
        request,
        "list/detail.html",
        {
            "pokemon": pokemon,
            "stats": stats,
            "image": image,
            "height": pokemon["height"] / 10,
            "weight": pokemon["weight"] / 10,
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
