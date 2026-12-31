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


class Tile(models.Model):
    """One of the 42 different tiles in the set, with its photo.

    The tiles are loaded by a migration, so every copy of the app
    starts with all 42.
    """

    class Suit(models.TextChoices):
        """The groups of tiles in a Hong Kong set."""

        CHARACTERS = 'characters', '萬子 Characters'
        DOTS = 'dots', '筒子 Dots'
        BAMBOO = 'bamboo', '索子 Bamboo'
        WINDS = 'winds', '風牌 Winds'
        DRAGONS = 'dragons', '三元牌 Dragons'
        FLOWERS = 'flowers', '花 Flowers'
        SEASONS = 'seasons', '四季 Seasons'

    code = models.CharField(max_length=5, unique=True)
    suit = models.CharField(max_length=10, choices=Suit.choices)
    # Winds and dragons have no number.
    number = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(9)],
    )
    name_en = models.CharField('English name', max_length=30)
    name_zh = models.CharField('Chinese name', max_length=10)
    photo = models.CharField(
        max_length=60,
        help_text='File name of the photo in static/images/tiles.',
    )

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.name_zh} {self.name_en}'

    @property
    def photo_path(self):
        """Where the photo is, for the static tag."""
        return f'images/tiles/{self.photo}'

    @property
    def small_path(self):
        """A small copy, for pages that show many tiles at once."""
        name = self.photo.rsplit('.', 1)[0]
        return f'images/tiles/small/{name}.webp'


class PhotoScan(models.Model):
    """One use of the photo reader, to keep the cost down.

    This only notes who and when. The photo is never saved.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='photo_scans',
    )
    created = models.DateTimeField(auto_now_add=True, db_index=True)

    def __str__(self):
        return f'{self.user}, {self.created:%d %b %Y %H:%M}'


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
        """The round wind as one character."""
        return self.get_round_wind_display()[0]

    def price_for(self, fan):
        """What the discarder and the others pay for this many fan."""
        if fan >= self.top_fan:
            return self.top_discarder, self.top_others
        if fan >= self.middle_fan:
            return self.middle_discarder, self.middle_others
        return self.low_discarder, self.low_others

    def go_back_to(self, hand):
        """Put the dealer and round back to how they were for this hand."""
        self.dealer_seat = hand.dealer.seat
        self.round_wind = hand.round_wind

    def move_on_from(self, hand):
        """Get ready for the next hand.

        A dealer who wins stays dealer. Otherwise the next seat deals,
        and the round changes once everyone has had a turn.
        """
        self.go_back_to(hand)
        if hand.winner_id != hand.dealer_id:
            self.dealer_seat = self.dealer_seat % 4 + 1
            if self.dealer_seat == 1:
                winds = Wind.values
                now = winds.index(self.round_wind)
                self.round_wind = winds[(now + 1) % 4]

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
    def wind(self):
        """This player's seat wind. The dealer is always East."""
        return Wind.values[(self.seat - self.night.dealer_seat) % 4]

    @property
    def score(self):
        """Pounds won or lost so far, added up from every hand."""
        return sum(
            (hand.payments[self.pk] for hand in self.night.hands.all()),
            Decimal(0),
        )

    @property
    def money_change(self):
        """Pounds won, or a minus number if they lost."""
        if self.start_money is None or self.end_money is None:
            return None
        return self.end_money - self.start_money - self.top_up


class Hand(models.Model):
    """One winning hand. No discarder means it was self-drawn.

    On a false win, the discarder is whoever wrongly said they had won,
    and the winner is the person who really had the winning hand.
    """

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
    false_win = models.BooleanField(default=False)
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

    @property
    def payments(self):
        """What each player gets, by player id. Minus means they pay."""
        night = self.night
        discarder_pays, others_pay = night.price_for(self.fan)
        result = {}
        for player in night.players.all():
            if player.pk == self.winner_id:
                continue
            is_discarder = player.pk == self.discarder_id
            if self.false_win:
                pays = night.false_win if is_discarder else Decimal(0)
            elif self.discarder_id is None:
                pays = night.self_draw
            else:
                pays = discarder_pays if is_discarder else others_pay
            result[player.pk] = -pays
        # The winner gets exactly what the others pay.
        result[self.winner_id] = -sum(result.values())
        return result
