import requests
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from list.models import Pokemon


API_URL = "https://pokeapi.co/api/v2/pokemon"


class Command(BaseCommand):
    help = "Import the first 251 Pokémon and their details from PokeAPI."

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=251,
            help="Number of Pokémon to import (from 1 to 251).",
        )

    def handle(self, *args, **options):
        limit = options["limit"]
        if not 1 <= limit <= 251:
            raise CommandError("--limit must be between 1 and 251.")

        pokemon_data = []
        for pokedex_id in range(1, limit + 1):
            try:
                response = requests.get(
                    f"{API_URL}/{pokedex_id}/",
                    timeout=15,
                )
                response.raise_for_status()
                data = response.json()

                sprites = data.get("sprites") or {}
                artwork = (
                    sprites.get("other", {}).get("official-artwork", {})
                )
                image_url = (
                    artwork.get("front_default")
                    or sprites.get("front_default")
                    or ""
                )
                stats = {
                    entry["stat"]["name"].replace("-", "_"): entry["base_stat"]
                    for entry in data["stats"]
                }

                pokemon_data.append(
                    {
                        "pokedex_id": pokedex_id,
                        "name": data["name"],
                        "image_url": image_url,
                        "types": [
                            entry["type"]["name"] for entry in data["types"]
                        ],
                        "height": data["height"],
                        "weight": data["weight"],
                        "stats": stats,
                        "cry_url": (
                            data.get("cries", {}).get("latest")
                            or data.get("cries", {}).get("legacy")
                            or ""
                        ),
                    }
                )
            except (
                requests.RequestException,
                ValueError,
                KeyError,
                TypeError,
            ) as error:
                raise CommandError(
                    f"Could not import Pokémon #{pokedex_id}: {error}"
                ) from error

        with transaction.atomic():
            for pokemon in pokemon_data:
                pokedex_id = pokemon.pop("pokedex_id")
                Pokemon.objects.update_or_create(
                    pokedex_id=pokedex_id,
                    defaults=pokemon,
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Imported or updated {limit} Pokémon in the database."
            )
        )
