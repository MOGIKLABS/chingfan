"""Database tables for the scorebook."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Wind(models.TextChoices):
    """The four winds, used for the round."""

    EAST = 'east', '東 East'
    SOUTH = 'south', '南 South'
    WEST = 'west', '西 West'
    NORTH = 'north', '北 North'


class GameNight(models.Model):
    """One evening of mahjong, run by a host."""

    title = models.CharField(max_length=60)
    date = models.DateField()
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='hosted_nights',
    )
    minimum_fan = models.PositiveSmallIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(13)],
    )
    round_wind = models.CharField(
        max_length=5, choices=Wind.choices, default=Wind.EAST
    )
    dealer_seat = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(4)],
    )

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.title} ({self.date})'

    @property
    def round_tile(self):
        """The round wind as one character, for its tile."""
        return self.get_round_wind_display()[0]


class Player(models.Model):
    """Someone sitting at the table for one game night."""

    night = models.ForeignKey(
        GameNight, on_delete=models.CASCADE, related_name='players'
    )
    name = models.CharField(max_length=30)
    seat = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(4)]
    )
    account = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='seats',
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ['night', 'seat']
        constraints = [
            models.UniqueConstraint(
                fields=['night', 'seat'], name='one_player_per_seat'
            ),
            models.UniqueConstraint(
                fields=['night', 'name'], name='names_differ_in_a_night'
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def is_dealer(self):
        """True for the player who is dealer now."""
        return self.seat == self.night.dealer_seat

    @property
    def wind_tile(self):
        """This player's seat wind. The dealer is always East."""
        return Wind.labels[(self.seat - self.night.dealer_seat) % 4][0]


class Hand(models.Model):
    """One winning hand. No discarder means it was self-drawn."""

    night = models.ForeignKey(
        GameNight, on_delete=models.CASCADE, related_name='hands'
    )
    winner = models.ForeignKey(
        Player, on_delete=models.CASCADE, related_name='wins'
    )
    discarder = models.ForeignKey(
        Player,
        on_delete=models.CASCADE,
        related_name='discards',
        null=True,
        blank=True,
    )
    dealer = models.ForeignKey(
        Player, on_delete=models.CASCADE, related_name='hands_as_dealer'
    )
    round_wind = models.CharField(max_length=5, choices=Wind.choices)
    tiles = models.JSONField(default=list, blank=True)
    flowers = models.JSONField(default=list, blank=True)
    extras = models.JSONField(default=list, blank=True)
    fan = models.PositiveSmallIntegerField(default=0)
    points = models.PositiveIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['night', 'id']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(discarder__isnull=True)
                | ~models.Q(discarder=models.F('winner')),
                name='winner_is_not_discarder',
            ),
        ]

    def __str__(self):
        return f'{self.winner} won with {self.fan} fan'
