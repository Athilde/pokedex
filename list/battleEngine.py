from typing import Optional

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Battle, BattlePokemon, BattleTurn, Team


# Creates a battle and snapshots both teams' five fighters.
@transaction.atomic
def startBattle(teamOne: Team, teamTwo: Team) -> Battle:
    if teamOne.pk is None or teamTwo.pk is None:
        raise ValidationError("Both teams must be saved before a battle.")
    if teamOne.pk == teamTwo.pk:
        raise ValidationError("A team cannot battle against itself.")

    teams = (
        (1, teamOne.get_members_for_battle()),
        (2, teamTwo.get_members_for_battle()),
    )

    battle = Battle(team_one=teamOne, team_two=teamTwo)
    battle.save()

    for side, members in teams:
        for member in members:
            stats = member.pokemon.stats
            for statName in ("hp", "attack", "defense"):
                if type(stats.get(statName)) is not int or stats[statName] < 1:
                    raise ValidationError(
                        f"{member.pokemon} is missing a valid {statName} stat."
                    )

            BattlePokemon.objects.create(
                battle=battle,
                pokemon=member.pokemon,
                side=side,
                position=member.position,
                max_hp=stats["hp"],
                current_hp=stats["hp"],
                attack=stats["attack"],
                defense=stats["defense"],
            )

    return battle


# Finds the first living fighter on a side in team order.
def _activeFighter(battle: Battle, side: int) -> Optional[BattlePokemon]:
    return (
        BattlePokemon.objects.select_for_update()
        .filter(battle=battle, side=side, current_hp__gt=0)
        .order_by("position", "pk")
        .first()
    )


# Performs one attack, records it, and advances the battle state.
@transaction.atomic
def performTurn(battleId: int) -> BattleTurn:
    battle = Battle.objects.select_for_update().select_related(
        "team_one", "team_two"
    ).get(pk=battleId)
    if battle.status != "in_progress":
        raise ValidationError("This battle has already finished.")

    attackingSide = battle.current_side
    defendingSide = 2 if attackingSide == 1 else 1
    attacker = _activeFighter(battle, attackingSide)
    defender = _activeFighter(battle, defendingSide)

    if attacker is None or defender is None:
        raise ValidationError(
            "Both teams must have a living Pokémon to take a turn."
        )

    calculatedDamage = max(
        1,
        (attacker.attack * 10) // defender.defense,
    )
    damage = min(calculatedDamage, defender.current_hp)
    defender.current_hp -= damage
    defender.save(update_fields=("current_hp",))

    battle.turn_number += 1
    turn = BattleTurn.objects.create(
        battle=battle,
        turn_number=battle.turn_number,
        attacker=attacker,
        defender=defender,
        damage=damage,
        defender_hp_after=defender.current_hp,
    )

    teamDefeated = not BattlePokemon.objects.filter(
        battle=battle,
        side=defendingSide,
        current_hp__gt=0,
    ).exists()

    if teamDefeated:
        battle.status = "finished"
        battle.winner = (
            battle.team_one if attackingSide == 1 else battle.team_two
        )
        battle.finished_at = timezone.now()
    else:
        battle.current_side = defendingSide

    battle.save(
        update_fields=(
            "turn_number",
            "current_side",
            "status",
            "winner",
            "finished_at",
        )
    )
    return turn
