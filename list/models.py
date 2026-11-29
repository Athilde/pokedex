from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


# Stores Pokémon details imported from PokeAPI.
class Pokemon(models.Model):
    pokedex_id = models.PositiveSmallIntegerField(
        unique=True,
        validators=[MinValueValidator(1), MaxValueValidator(251)],
    )
    name = models.CharField(max_length=100, blank=True, default="")
    image_url = models.URLField(blank=True, default="")
    types = models.JSONField(default=list, blank=True)
    height = models.PositiveSmallIntegerField(null=True, blank=True)
    weight = models.PositiveSmallIntegerField(null=True, blank=True)
    stats = models.JSONField(default=dict, blank=True)
    cry_url = models.URLField(blank=True, default="")

    # Run field validation whenever a Pokémon reference is saved.
    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    # Shows the Pokédex number in a readable format.
    def __str__(self):
        if self.name:
            return f"{self.name.title()} (#{self.pokedex_id:03d})"
        return f"Pokémon #{self.pokedex_id:03d}"


# Stores a named team and the name of its owner.
class Team(models.Model):
    name = models.CharField(max_length=100)
    owner_name = models.CharField(max_length=100, default="Joueur")
    created_at = models.DateTimeField(auto_now_add=True)

    # Returns the ordered team members, or rejects an incomplete team before battle.
    def get_members_for_battle(self):
        members = list(
            self.members.select_related("pokemon").order_by("position")
        )

        if len(members) != 5:
            raise ValidationError(
                "The team must contain exactly five Pokémon to battle."
            )

        return members

    # Shows the team's name in Django's admin and other text displays.
    def __str__(self):
        return self.name


# Links one Pokémon to a team and assigns it a position from 1 to 5.
class TeamMember(models.Model):
    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="members",
    )
    pokemon = models.ForeignKey(
        Pokemon,
        on_delete=models.PROTECT,
        related_name="team_members",
    )
    position = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    # Prevents the same Pokémon or position from appearing twice in a team.
    def clean(self):
        super().clean()

        if not self.team_id:
            return

        other_members = TeamMember.objects.filter(team_id=self.team_id)
        if self.pk:
            other_members = other_members.exclude(pk=self.pk)

        if (
            self.pokemon_id
            and other_members.filter(pokemon_id=self.pokemon_id).exists()
        ):
            raise ValidationError(
                {"pokemon": "This Pokémon is already in the team."}
            )

        if (
            self.position
            and other_members.filter(position=self.position).exists()
        ):
            raise ValidationError(
                {"position": "This position is already occupied."}
            )

    # Runs validation before writing the team member to the database.
    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    # Shows the team name and slot in text displays.
    def __str__(self):
        return f"{self.team.name} - position {self.position}"


BATTLE_SIDE_CHOICES = (
    (1, "Team 1"),
    (2, "Team 2"),
)


# Stores the teams, turn state, and final result of a battle.
class Battle(models.Model):
    STATUS_CHOICES = (
        ("in_progress", "In progress"),
        ("finished", "Finished"),
    )

    team_one = models.ForeignKey(
        Team,
        on_delete=models.PROTECT,
        related_name="battles_as_team_one",
    )
    team_two = models.ForeignKey(
        Team,
        on_delete=models.PROTECT,
        related_name="battles_as_team_two",
    )
    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default="in_progress",
    )
    current_side = models.PositiveSmallIntegerField(
        choices=BATTLE_SIDE_CHOICES,
        default=1,
    )
    turn_number = models.PositiveIntegerField(default=0)
    winner = models.ForeignKey(
        Team,
        on_delete=models.PROTECT,
        related_name="won_battles",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    # Prevents a team from facing itself or a non-participant from winning.
    def clean(self):
        super().clean()

        if self.team_one_id and self.team_one_id == self.team_two_id:
            raise ValidationError("A team cannot battle against itself.")

        if self.winner_id and self.winner_id not in (
            self.team_one_id,
            self.team_two_id,
        ):
            raise ValidationError("The winner must be one of the battle teams.")

    # Validates battle state before saving it.
    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    # Shows the participating teams in text displays.
    def __str__(self):
        return f"{self.team_one} vs {self.team_two}"


# Stores a fighter's battle-only stats and current HP.
class BattlePokemon(models.Model):
    battle = models.ForeignKey(
        Battle,
        on_delete=models.CASCADE,
        related_name="fighters",
    )
    pokemon = models.ForeignKey(
        Pokemon,
        on_delete=models.PROTECT,
        related_name="battle_appearances",
    )
    side = models.PositiveSmallIntegerField(choices=BATTLE_SIDE_CHOICES)
    position = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    max_hp = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    current_hp = models.PositiveSmallIntegerField()
    attack = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    defense = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    types = models.JSONField(default=list, blank=True)

    # Ensures a fighter's current HP does not exceed its battle maximum.
    def clean(self):
        super().clean()

        if self.max_hp and self.current_hp > self.max_hp:
            raise ValidationError(
                {"current_hp": "Current HP cannot exceed maximum HP."}
            )

    # Validates the fighter's snapshot before saving it.
    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    # Shows the fighter's side and position in text displays.
    def __str__(self):
        return f"{self.pokemon} - side {self.side}, position {self.position}"


# Records one attack and the defender's resulting HP.
class BattleTurn(models.Model):
    battle = models.ForeignKey(
        Battle,
        on_delete=models.CASCADE,
        related_name="turns",
    )
    turn_number = models.PositiveIntegerField()
    attacker = models.ForeignKey(
        BattlePokemon,
        on_delete=models.CASCADE,
        related_name="attacks",
    )
    defender = models.ForeignKey(
        BattlePokemon,
        on_delete=models.CASCADE,
        related_name="received_attacks",
    )
    damage = models.PositiveIntegerField()
    type_multiplier = models.DecimalField(max_digits=4, decimal_places=2)
    defender_hp_after = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    # Identifies this attack in the battle history.
    def __str__(self):
        return f"Turn {self.turn_number} of battle {self.battle_id}"
