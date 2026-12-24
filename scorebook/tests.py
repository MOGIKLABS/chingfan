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


class AccountTests(TestCase):
    """Registering, logging in and logging out."""

    password = 'green-dragon-88'

    def test_home_sends_you_to_log_in_first(self):
        """You can't see game nights while logged out."""
        response = self.client.get('/')
        self.assertRedirects(response, '/login/?next=/')

    def test_register_logs_you_in_with_a_message(self):
        """A new account works straight away."""
        response = self.client.post(
            '/register/',
            {
                'username': 'newplayer',
                'password1': self.password,
                'password2': self.password,
            },
            follow=True,
        )
        self.assertContains(response, 'Welcome, newplayer!')
        self.assertContains(response, 'Log out')

    def test_register_refuses_passwords_that_differ(self):
        """A typing mistake shows an error and makes no account."""
        self.client.post(
            '/register/',
            {
                'username': 'newplayer',
                'password1': self.password,
                'password2': 'something-else-99',
            },
        )
        self.assertFalse(get_user_model().objects.exists())

    def test_log_in_and_out(self):
        """The page always says whether you are logged in."""
        get_user_model().objects.create_user('auntie', password=self.password)
        response = self.client.post(
            '/login/',
            {'username': 'auntie', 'password': self.password},
            follow=True,
        )
        self.assertContains(response, 'Welcome back, auntie!')
        response = self.client.post('/logout/', follow=True)
        self.assertContains(response, 'Not logged in')

    def test_wrong_password_is_refused(self):
        """A wrong password shows an error."""
        get_user_model().objects.create_user('auntie', password=self.password)
        response = self.client.post(
            '/login/', {'username': 'auntie', 'password': 'wrong'}
        )
        self.assertContains(response, 'Please enter a correct username')
