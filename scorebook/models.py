"""Database tables for the scorebook."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Wind(models.TextChoices):
    """The four winds, used for the round."""

    EAST = 'east', '東 East'
    SOUTH = 'south', '南 South'
    WEST = 'west', '西 West'
    NORTH = 'north', '北 North'


class Prices(models.Model):
    """What each hand costs, in pounds.

    This has no table of its own. House rules and game nights both
    copy these columns, already filled in with one family's prices.
    """

    minimum_fan = models.PositiveSmallIntegerField(
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(13)],
    )
    low_discarder = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('0.50'),
        validators=[MinValueValidator(0)],
    )
    low_others = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('0.20'),
        validators=[MinValueValidator(0)],
    )
    middle_fan = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(1), MaxValueValidator(13)],
    )
    middle_discarder = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('0.70'),
        validators=[MinValueValidator(0)],
    )
    middle_others = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('0.30'),
        validators=[MinValueValidator(0)],
    )
    top_fan = models.PositiveSmallIntegerField(
        default=7,
        validators=[MinValueValidator(1), MaxValueValidator(13)],
    )
    top_discarder = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(0)],
    )
    top_others = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('0.50'),
        validators=[MinValueValidator(0)],
    )
    self_draw = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(0)],
    )
    false_win = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('2.00'),
        validators=[MinValueValidator(0)],
    )

    class Meta:
        abstract = True

    @property
    def price_rows(self):
        """The three price levels, ready to show in a table."""
        return [
            {
                'fan': getattr(self, f'{fan}_fan'),
                'discarder': getattr(self, f'{level}_discarder'),
                'others': getattr(self, f'{level}_others'),
            }
            for fan, level in [
                ('minimum', 'low'), ('middle', 'middle'), ('top', 'top')
            ]
        ]


class HouseRules(Prices):
    """One person's own prices, used for every new night they host."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='house_rules',
    )

    class Meta:
        verbose_name_plural = 'house rules'

    def __str__(self):
        return f'House rules for {self.user}'

    def copy_to(self, night):
        """Give a night its own copy, so later changes don't touch it."""
        for field in Prices._meta.get_fields():
            setattr(night, field.name, getattr(self, field.name))


class GameNight(Prices):
    """One evening of mahjong, run by a host."""

    title = models.CharField(max_length=60)
    date = models.DateField()
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='hosted_nights',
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

    @property
    def money_check(self):
        """Compare the money brought with the money left.

        Gives nothing until every player has both amounts.
        """
        players = self.players.all()
        if not players or any(p.money_change is None for p in players):
            return None
        brought = sum(p.start_money + p.top_up for p in players)
        left = sum(p.end_money for p in players)
        return {
            'brought': brought,
            'left': left,
            'difference': abs(brought - left),
        }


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

    start_money = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    top_up = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=0,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    end_money = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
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

    @property
    def money_change(self):
        """Pounds won, or a minus number if they lost."""
        if self.start_money is None or self.end_money is None:
            return None
        return self.end_money - self.start_money - self.top_up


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
