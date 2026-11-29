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
