"""Automated tests for the scorebook."""

from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

from .models import GameNight, Hand, HouseRules, Player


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

    def test_money_follows_the_person_not_the_seat(self):
        """If A moves to seat 2, A's money goes too."""
        self.night.players.filter(name='A').update(start_money=20)
        self.client.post(
            f'/nights/{self.night.pk}/edit/',
            {**self.form, 'player1': 'E', 'player2': 'A'},
        )
        self.assertEqual(self.names(), ['E', 'A', 'C', 'D'])
        self.assertEqual(self.night.players.get(name='A').start_money, 20)
        self.assertIsNone(self.night.players.get(name='E').start_money)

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


class MoneyTests(TestCase):
    """The money log."""

    def setUp(self):
        """One night with A, B, C and D, hosted by the person logged in."""
        users = get_user_model().objects
        self.host = users.create_user('host')
        self.other = users.create_user('other')
        self.night = self.make_night()
        self.address = f'/nights/{self.night.pk}/money/'
        self.client.force_login(self.host)

    def make_night(self):
        """A night with four players and no hands."""
        night = GameNight.objects.create(
            title='Test night', date=date(2026, 12, 25), host=self.host
        )
        for seat, name in enumerate('ABCD', start=1):
            Player.objects.create(night=night, name=name, seat=seat)
        return night

    def save(self, *rows, night=None):
        """Send the form. Each row is start, top up and left."""
        night = night or self.night
        data = {'form-TOTAL_FORMS': 4, 'form-INITIAL_FORMS': 4}
        for i, player in enumerate(night.players.all()):
            data[f'form-{i}-id'] = player.pk
            for name, value in zip(
                ['start_money', 'top_up', 'end_money'], rows[i]
            ):
                data[f'form-{i}-{name}'] = value
        return self.client.post(
            f'/nights/{night.pk}/money/', data, follow=True
        )

    def test_shows_who_won_and_lost(self):
        """Top ups count as money brought. No hands are needed."""
        response = self.save(
            (20, '', '26.50'), (20, '', 20), (20, '', '23.50'), (20, 10, 20)
        )
        self.assertContains(response, 'Money saved.')
        self.assertContains(response, 'Won £6.50')
        self.assertContains(response, 'Lost £10.00')
        self.assertContains(response, 'Even')
        self.assertContains(response, 'The totals match.')

    def test_warns_when_totals_do_not_match(self):
        """50p has gone missing."""
        response = self.save(
            (20, '', '19.50'), (20, '', 20), (20, '', 20), (20, '', 20)
        )
        self.assertContains(response, '£0.50 is missing')

    def test_start_can_be_saved_before_the_end(self):
        """Nothing is worked out until the end amounts are in."""
        response = self.save(*[(20, '', '')] * 4)
        self.assertContains(response, 'Not yet', count=4)
        self.assertNotContains(response, 'The totals')

    def test_losing_everything_counts_as_zero(self):
        """Zero left is an answer, not an empty box."""
        response = self.save(
            (20, '', 40), (20, '', 20), (20, '', 20), (20, '', 0)
        )
        self.assertContains(response, 'Lost £20.00')

    def test_bad_amounts_are_refused(self):
        """No minus money, and no end without a start."""
        response = self.save((-1, '', ''), ('', '', 5), *[('', '', '')] * 2)
        self.assertContains(response, 'greater than or equal to 0')
        self.assertContains(response, 'Fill in the start too.')
        self.assertFalse(Player.objects.exclude(end_money=None).exists())

    def test_players_can_look_but_not_change(self):
        """A player sees the results, without the form."""
        self.night.players.filter(seat=2).update(account=self.other)
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(self.address), 'Save')
        response = self.save(*[(20, '', 20)] * 4)
        self.assertContains(response, 'Only the host can change the money.')
        self.assertFalse(Player.objects.exclude(end_money=None).exists())

    def test_strangers_are_sent_back(self):
        """Someone outside the night can't see the money."""
        self.client.force_login(self.other)
        self.assertRedirects(self.client.get(self.address), '/')

    def test_running_total_adds_up_nights(self):
        """A wins 6 one night and 10 the next."""
        self.save((20, '', 26), (20, '', 14), (20, '', 20), (20, '', 20))
        self.save(
            (20, '', 30), (20, '', 10), (20, '', 20), (20, '', 20),
            night=self.make_night(),
        )
        response = self.client.get('/')
        self.assertContains(response, 'Won £16.00')
        self.assertContains(response, 'Lost £16.00')


class HouseRulesTests(TestCase):
    """Setting your own prices."""

    prices = {
        'minimum_fan': 3,
        'low_discarder': '0.50',
        'low_others': '0.20',
        'middle_fan': 4,
        'middle_discarder': '0.70',
        'middle_others': '0.30',
        'top_fan': 7,
        'top_discarder': '1.00',
        'top_others': '0.50',
        'self_draw': '1.00',
        'false_win': '2.00',
    }

    def setUp(self):
        """Log in as someone who has never set any rules."""
        users = get_user_model().objects
        self.host = users.create_user('host')
        self.other = users.create_user('other')
        self.client.force_login(self.host)

    def save(self, **changes):
        """Send the form with some prices changed."""
        return self.client.post(
            '/rules/', {**self.prices, **changes}, follow=True
        )

    def start_night(self):
        """Start a night through the website, and return it."""
        self.client.post('/nights/new/', NightTests.form)
        return GameNight.objects.first()

    def test_prices_are_already_filled_in(self):
        """The form opens with the usual prices."""
        form = self.client.get('/rules/').context['form']
        for name, value in self.prices.items():
            self.assertEqual(form[name].value(), Decimal(value), name)

    def test_my_prices_are_remembered(self):
        """They are there next time, and used for the next night."""
        self.assertContains(self.save(top_discarder='5'), 'rules saved.')
        self.save(low_others='0.10', top_discarder='5')
        self.assertEqual(HouseRules.objects.count(), 1)
        self.assertContains(self.client.get('/rules/'), 'value="5.00"')
        night = self.start_night()
        self.assertEqual(night.top_discarder, 5)
        self.assertEqual(night.low_others, Decimal('0.10'))
        page = self.client.get(f'/nights/{night.pk}/')
        self.assertContains(page, '£5.00')

    def test_old_nights_keep_their_prices(self):
        """Changing the rules doesn't alter a night already started."""
        night = self.start_night()
        self.save(top_discarder='5')
        night.refresh_from_db()
        self.assertEqual(night.top_discarder, 1)

    def test_editing_a_night_keeps_its_prices(self):
        """Fixing a name doesn't bring in the new prices."""
        night = self.start_night()
        self.save(top_discarder='5')
        self.client.post(
            f'/nights/{night.pk}/edit/', {**NightTests.form, 'player1': 'E'}
        )
        night.refresh_from_db()
        self.assertEqual(night.top_discarder, 1)

    def test_everyone_has_their_own_rules(self):
        """My prices don't change anyone else's."""
        self.save(top_discarder='5')
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get('/rules/'), 'value="5.00"')

    def test_mistakes_are_refused(self):
        """Levels must go up, and nobody pays more than the discarder."""
        response = self.save(middle_fan=3, low_others='0.60', self_draw='-1')
        self.assertContains(response, 'more than 3 fan')
        self.assertContains(response, 'pay more than the discarder')
        self.assertContains(response, 'greater than or equal to 0')
        self.assertFalse(HouseRules.objects.exists())

    def test_you_must_log_in(self):
        """The page is private."""
        self.client.logout()
        self.assertRedirects(
            self.client.get('/rules/'), '/login/?next=/rules/'
        )
