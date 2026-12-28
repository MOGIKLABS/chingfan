"""Automated tests for the scorebook."""

from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.db import IntegrityError
from django.test import TestCase

from .models import GameNight, Hand, HouseRules, Player, Tile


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
        winds = [player.wind for player in self.night.players.all()]
        self.assertEqual(winds, ['north', 'east', 'south', 'west'])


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


class HandTests(TestCase):
    """Recording, correcting and deleting a hand."""

    def setUp(self):
        """One night with A dealing, hosted by the person logged in."""
        users = get_user_model().objects
        self.host = users.create_user('host')
        self.other = users.create_user('other')
        self.night = GameNight.objects.create(
            title='Test night', date=date(2026, 12, 26), host=self.host
        )
        self.a, self.b, self.c, self.d = [
            Player.objects.create(night=self.night, name=name, seat=seat)
            for seat, name in enumerate('ABCD', start=1)
        ]
        self.new = f'/nights/{self.night.pk}/hands/new/'
        self.client.force_login(self.host)

    def record(self, winner, kind, other=None, fan=3, address=None):
        """Press Save on the last screen."""
        data = {'winner': winner.pk, 'kind': kind, 'fan': fan}
        data['count'] = self.night.hands.count()
        if other:
            data['other'] = other.pk
        return self.client.post(address or self.new, data, follow=True)

    def scores(self):
        """Everyone's score in seat order, as text."""
        night = GameNight.objects.get(pk=self.night.pk)
        return [f'{player.score:.2f}' for player in night.players.all()]

    def table(self):
        """Who deals next, and the round."""
        self.night.refresh_from_db()
        return self.night.dealer_seat, self.night.round_wind

    def test_each_price_level(self):
        """3 fan is small, 4 to 6 is middle, 7 and up is big."""
        for fan, expected in [
            (3, ['0.90', '-0.50', '-0.20', '-0.20']),
            (4, ['1.30', '-0.70', '-0.30', '-0.30']),
            (6, ['1.30', '-0.70', '-0.30', '-0.30']),
            (7, ['2.00', '-1.00', '-0.50', '-0.50']),
            (13, ['2.00', '-1.00', '-0.50', '-0.50']),
        ]:
            with self.subTest(fan=fan):
                self.night.hands.all().delete()
                self.record(self.a, 'discard', self.b, fan)
                self.assertEqual(self.scores(), expected)

    def test_self_draw_costs_everyone_the_same(self):
        """All three pay the self-draw price."""
        self.record(self.b, 'self')
        self.assertEqual(self.scores(), ['-1.00', '3.00', '-1.00', '-1.00'])

    def test_false_win(self):
        """D called it wrongly, so D pays A, who really had it."""
        self.record(self.a, 'false', self.d)
        self.assertEqual(self.scores(), ['2.00', '0.00', '0.00', '-2.00'])

    def test_scores_add_up_to_zero(self):
        """Money only moves between players."""
        self.record(self.a, 'discard', self.b, 3)
        self.record(self.c, 'self', fan=9)
        self.record(self.d, 'false', self.a)
        self.record(self.b, 'discard', self.d, 5)
        self.assertEqual(sum(Decimal(x) for x in self.scores()), 0)

    def test_going_back_keeps_the_answers(self):
        """The How screen still marks what was chosen."""
        answers = f'winner={self.a.pk}&kind=discard&other={self.b.pk}&fan=5'
        page = self.client.get(f'{self.new}?{answers}&step=how')
        self.assertContains(page, 'aria-current="true"', count=1)
        self.assertContains(page, 'fan=5')
        self.assertEqual(self.night.hands.count(), 0)

    def test_nonsense_answers_are_ignored(self):
        """Nobody can discard to themselves, or win with 2 fan."""
        self.record(self.a, 'discard', self.a)
        self.record(self.a, 'self', fan=2)
        self.record(self.a, 'self', fan='lots')
        self.assertEqual(self.night.hands.count(), 0)

    def test_a_double_tap_saves_once(self):
        """The same page sent twice makes one hand."""
        data = {'winner': self.a.pk, 'kind': 'self', 'fan': 3, 'count': 0}
        self.client.post(self.new, data)
        self.client.post(self.new, data)
        self.assertEqual(self.night.hands.count(), 1)

    def test_dealer_stays_after_winning(self):
        """A deals and wins, so A deals again."""
        self.record(self.a, 'self')
        self.assertEqual(self.table(), (1, 'east'))

    def test_dealer_and_round_move_on(self):
        """After all four have dealt and lost, the South round starts."""
        for winner, expected in [
            (self.b, (2, 'east')),
            (self.c, (3, 'east')),
            (self.d, (4, 'east')),
            (self.a, (1, 'south')),
        ]:
            self.record(winner, 'self')
            self.assertEqual(self.table(), expected)

    def test_edit_opens_with_the_saved_answers(self):
        """It starts on the last screen, filled in."""
        self.record(self.a, 'discard', self.b, 5)
        page = self.client.get(f'/hands/{self.night.hands.get().pk}/edit/')
        self.assertContains(page, 'Gets £1.30')
        self.assertContains(page, 'B <span lang="zh-HK">出銃</span>')

    def test_edit_updates_scores_and_dealer(self):
        """B's win was really A's, so A should still be dealing."""
        self.record(self.b, 'self')
        address = f'/hands/{self.night.hands.get().pk}/edit/'
        response = self.record(self.a, 'self', address=address)
        self.assertContains(response, 'Hand updated.')
        self.assertEqual(self.scores()[0], '3.00')
        self.assertEqual(self.table(), (1, 'east'))

    def test_editing_an_older_hand_leaves_the_dealer(self):
        """Only the newest hand decides who deals next."""
        self.record(self.b, 'self')
        self.record(self.c, 'self')
        address = f'/hands/{self.night.hands.first().pk}/edit/'
        self.record(self.a, 'self', address=address)
        self.assertEqual(self.table(), (3, 'east'))

    def test_delete_asks_first_then_puts_things_back(self):
        """Scores and dealer go back to how they were."""
        self.record(self.b, 'self')
        address = f'/hands/{self.night.hands.get().pk}/delete/'
        self.assertContains(self.client.get(address), 'Delete this hand?')
        self.assertEqual(self.night.hands.count(), 1)
        response = self.client.post(address, follow=True)
        self.assertContains(response, 'Hand deleted.')
        self.assertEqual(self.scores(), ['0.00'] * 4)
        self.assertEqual(self.table(), (1, 'east'))

    def test_players_can_look_but_not_change(self):
        """A player sees the scores, but no buttons and no edit pages."""
        self.record(self.a, 'self')
        self.b.account = self.other
        self.b.save()
        self.client.force_login(self.other)
        page = self.client.get(f'/nights/{self.night.pk}/')
        self.assertContains(page, '+£3.00')
        self.assertNotContains(page, 'Someone won!')
        self.assertNotContains(page, '/hands/')
        hand = self.night.hands.get().pk
        for address in [
            self.new, f'/hands/{hand}/edit/', f'/hands/{hand}/delete/'
        ]:
            response = self.record(self.b, 'self', address=address)
            self.assertContains(response, 'Only the host can')
        self.assertEqual(self.night.hands.get().winner, self.a)


class TileTests(TestCase):
    """The migrations should load the whole set."""

    def test_every_tile_is_there(self):
        """Nine in each suit, four winds, three dragons, eight bonus."""
        expected = {
            'characters': 9, 'dots': 9, 'bamboo': 9, 'winds': 4,
            'dragons': 3, 'flowers': 4, 'seasons': 4,
        }
        for suit, count in expected.items():
            with self.subTest(suit=suit):
                self.assertEqual(Tile.objects.filter(suit=suit).count(), count)
        self.assertEqual(Tile.objects.count(), 42)

    def test_every_tile_has_its_own_photo(self):
        """No photo is missing or used twice."""
        photos = {tile.photo_path for tile in Tile.objects.all()}
        self.assertEqual(len(photos), 42)
        for photo in photos:
            with self.subTest(photo=photo):
                self.assertIsNotNone(finders.find(photo))

    def test_two_tiles_cannot_share_a_code(self):
        """The code 1w is taken, so a second one is refused."""
        with self.assertRaises(IntegrityError):
            Tile.objects.create(
                code='1w', suit='characters', name_en='Copy', name_zh='一萬'
            )

    def test_admin_shows_the_photos(self):
        """The admin list has a picture for all 42 tiles."""
        boss = get_user_model().objects.create_superuser('boss')
        self.client.force_login(boss)
        page = self.client.get('/admin/scorebook/tile/')
        self.assertContains(page, 'images/tiles/', count=42)

    def test_the_game_shows_the_photos(self):
        """Every page with seats shows the four wind photos."""
        host = get_user_model().objects.create_user('host')
        self.client.force_login(host)
        night = GameNight.objects.create(
            title='Test night', date=date(2026, 12, 28), host=host
        )
        for seat, name in enumerate('ABCD', start=1):
            Player.objects.create(night=night, name=name, seat=seat)
        table = f'/nights/{night.pk}/'
        for page in [
            '/nights/new/', table, f'{table}money/', f'{table}hands/new/'
        ]:
            response = self.client.get(page)
            for wind in ['East', 'South', 'West', 'North']:
                with self.subTest(page=page, wind=wind):
                    self.assertContains(response, f'alt="{wind} Wind"')
                    self.assertContains(response, f'wind-{wind.lower()}.png')
