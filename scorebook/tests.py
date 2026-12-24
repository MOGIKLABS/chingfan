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


class NightTests(TestCase):
    """Starting, opening, changing and deleting a game night."""

    form = {
        'title': 'Test night',
        'date': '2026-12-24',
        'player1': 'A',
        'player2': 'B',
        'player3': 'C',
        'player4': 'D',
    }

    def setUp(self):
        """Log in as the host and start one night."""
        users = get_user_model().objects
        self.host = users.create_user('host')
        self.other = users.create_user('other')
        self.client.force_login(self.host)
        self.first = self.client.post('/nights/new/', self.form, follow=True)
        self.night = GameNight.objects.get()

    def names(self):
        """Player names in seat order."""
        return [player.name for player in self.night.players.all()]

    def test_new_night_opens_at_the_table(self):
        """It has a host, four players and a message."""
        self.assertRedirects(self.first, f'/nights/{self.night.pk}/')
        self.assertContains(self.first, 'Test night is ready.')
        self.assertEqual(self.night.host, self.host)
        self.assertEqual(self.names(), ['A', 'B', 'C', 'D'])

    def test_empty_boxes_are_refused(self):
        """A missing player shows an error and saves nothing."""
        response = self.client.post(
            '/nights/new/', {**self.form, 'player3': ' '}
        )
        self.assertContains(response, 'This field is required.')
        self.assertEqual(GameNight.objects.count(), 1)

    def test_repeated_names_are_refused(self):
        """Capital letters don't make it a different name."""
        response = self.client.post(
            '/nights/new/', {**self.form, 'player2': 'a'}
        )
        self.assertContains(response, 'a is already at the table.')
        self.assertEqual(GameNight.objects.count(), 1)

    def test_edit_opens_filled_in(self):
        """The form shows what was saved."""
        response = self.client.get(f'/nights/{self.night.pk}/edit/')
        self.assertContains(response, 'value="Test night"')
        self.assertContains(response, 'value="2026-12-24"')
        self.assertContains(response, 'value="D"')

    def test_edit_can_swap_two_players(self):
        """A and B change seats."""
        response = self.client.post(
            f'/nights/{self.night.pk}/edit/',
            {**self.form, 'player1': 'B', 'player2': 'A'},
            follow=True,
        )
        self.assertContains(response, 'is updated.')
        self.assertEqual(self.names(), ['B', 'A', 'C', 'D'])

    def test_delete_asks_first(self):
        """Opening the page deletes nothing. Pressing the button does."""
        address = f'/nights/{self.night.pk}/delete/'
        self.assertContains(self.client.get(address), 'Delete this night?')
        self.assertEqual(GameNight.objects.count(), 1)
        response = self.client.post(address, follow=True)
        self.assertContains(response, 'is deleted.')
        self.assertEqual(GameNight.objects.count(), 0)

    def test_strangers_are_sent_back(self):
        """Someone else can't open, change or delete the night."""
        self.client.force_login(self.other)
        for page in ['', 'edit/', 'delete/']:
            response = self.client.post(
                f'/nights/{self.night.pk}/{page}', self.form, follow=True
            )
            self.assertRedirects(response, '/')
            self.assertContains(response, 'class="error"')
            self.assertNotContains(response, 'Test night')
        self.assertEqual(GameNight.objects.count(), 1)

    def test_players_can_look_but_not_change(self):
        """A player with an account sees the night without the buttons."""
        self.night.players.filter(seat=2).update(account=self.other)
        self.client.force_login(self.other)
        response = self.client.get('/')
        self.assertContains(response, 'Test night')
        self.assertNotContains(response, '/edit/')
        table = self.client.get(f'/nights/{self.night.pk}/')
        self.assertEqual(table.status_code, 200)
        response = self.client.get(
            f'/nights/{self.night.pk}/edit/', follow=True
        )
        self.assertContains(response, 'Only the host can change')

    def test_seat_winds_follow_the_dealer(self):
        """If seat 2 deals, seat 2 is East and seat 1 is North."""
        self.night.dealer_seat = 2
        self.night.save()
        winds = [player.wind_tile for player in self.night.players.all()]
        self.assertEqual(winds, ['北', '東', '南', '西'])
