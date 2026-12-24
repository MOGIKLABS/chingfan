"""Automated tests for the scorebook."""

from datetime import date

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

from .models import GameNight, Hand, Player


class TableTests(TestCase):
    """The database should refuse things that can't happen at a table."""

    def setUp(self):
        """Make one game night with players A and B."""
        host = get_user_model().objects.create_user('host')
        self.night = GameNight.objects.create(
            title='Test night', date=date(2026, 12, 24), host=host
        )
        self.a = Player.objects.create(night=self.night, name='A', seat=1)
        self.b = Player.objects.create(night=self.night, name='B', seat=2)

    def make_hand(self, discarder):
        """Save a hand won by player A."""
        return Hand.objects.create(
            night=self.night,
            winner=self.a,
            discarder=discarder,
            dealer=self.a,
            round_wind='east',
        )

    def test_two_players_cannot_share_a_seat(self):
        """Seat 1 is taken, so a second player there is refused."""
        with self.assertRaises(IntegrityError):
            Player.objects.create(night=self.night, name='C', seat=1)

    def test_two_players_cannot_share_a_name(self):
        """There is already an A at this table."""
        with self.assertRaises(IntegrityError):
            Player.objects.create(night=self.night, name='A', seat=3)

    def test_winner_cannot_be_the_discarder(self):
        """Nobody can win off their own discard."""
        with self.assertRaises(IntegrityError):
            self.make_hand(discarder=self.a)

    def test_self_drawn_hand_has_no_discarder(self):
        """A self-drawn win saves without a discarder."""
        self.assertIsNone(self.make_hand(discarder=None).discarder)

    def test_deleting_a_night_deletes_its_players_and_hands(self):
        """Nothing is left behind when a night goes."""
        self.make_hand(discarder=self.b)
        self.night.delete()
        self.assertEqual(Player.objects.count(), 0)
        self.assertEqual(Hand.objects.count(), 0)
