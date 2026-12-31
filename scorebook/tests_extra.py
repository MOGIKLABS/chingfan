"""Tests for player accounts, the round and dealer, and the hand guide."""

from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import GameNight, Player
from .patterns import PATTERNS


class NightPageTests(TestCase):
    """A night with A, B, C and D, hosted by the person logged in."""

    def setUp(self):
        """Make the night, and one more account to link."""
        users = get_user_model().objects
        self.host = users.create_user('host')
        self.other = users.create_user('other')
        self.night = GameNight.objects.create(
            title='Test night', date=date(2026, 12, 31), host=self.host
        )
        for seat, name in enumerate('ABCD', start=1):
            Player.objects.create(night=self.night, name=name, seat=seat)
        self.table = f'/nights/{self.night.pk}/'
        self.client.force_login(self.host)


class AccountLinkTests(NightPageTests):
    """Giving a player's account a view of the night."""

    def save(self, **boxes):
        """Send the form. Boxes left out are empty."""
        data = {'seat1': '', 'seat2': '', 'seat3': '', 'seat4': '', **boxes}
        return self.client.post(f'{self.table}accounts/', data, follow=True)

    def test_a_linked_player_can_look_but_not_change(self):
        """The night appears for them, without the host's buttons."""
        response = self.save(seat2='other')
        self.assertContains(response, 'Player accounts saved.')
        self.client.force_login(self.other)
        self.assertContains(self.client.get('/'), 'Test night')
        page = self.client.get(self.table)
        self.assertEqual(page.status_code, 200)
        for address in ['accounts/', 'round/', 'hands/new/']:
            self.assertNotContains(page, address)

    def test_emptying_the_box_takes_the_view_away(self):
        """An unlinked player is sent back."""
        self.save(seat2='other')
        self.save()
        self.client.force_login(self.other)
        self.assertRedirects(self.client.get(self.table), '/')

    def test_the_form_opens_filled_in(self):
        """It shows who is linked already."""
        self.save(seat3='other')
        page = self.client.get(f'{self.table}accounts/')
        self.assertContains(page, 'value="other"', count=1)

    def test_unknown_usernames_are_refused(self):
        """A spelling mistake shows an error and links nobody."""
        response = self.save(seat1='host', seat2='othr')
        self.assertContains(response, 'Nobody has registered as othr.')
        self.assertFalse(self.night.players.exclude(account=None).exists())

    def test_one_account_cannot_take_two_seats(self):
        """Nobody plays against themselves."""
        response = self.save(seat1='other', seat2='other')
        self.assertContains(response, 'other already has a seat.')
        self.assertFalse(self.night.players.exclude(account=None).exists())

    def test_only_the_host_can_link(self):
        """A linked player can't add their friends."""
        self.save(seat2='other')
        self.client.force_login(self.other)
        response = self.save(seat2='other', seat3='host')
        self.assertContains(response, 'Only the host can link accounts.')
        self.assertIsNone(self.night.players.get(seat=3).account)


class RoundTests(NightPageTests):
    """Changing the round or the dealer by hand."""

    def change(self, **data):
        """Press one of the buttons, then read the night again."""
        response = self.client.post(f'{self.table}round/', data, follow=True)
        self.night.refresh_from_db()
        return response

    def test_choose_the_dealer(self):
        """C deals, so C is East and the others follow."""
        response = self.change(dealer_seat='3')
        self.assertContains(response, 'C is now dealer.')
        winds = [player.wind for player in self.night.players.all()]
        self.assertEqual(winds, ['west', 'north', 'east', 'south'])

    def test_choose_the_round(self):
        """Changing the round leaves the dealer alone."""
        response = self.change(round_wind='south')
        self.assertContains(response, 'It is now the South round.')
        self.assertEqual(self.night.round_wind, 'south')
        self.assertEqual(self.night.dealer_seat, 1)

    def test_nonsense_is_refused(self):
        """There is no fifth seat, and no up wind."""
        for data in [{'dealer_seat': '5'}, {'round_wind': 'up'}, {}]:
            with self.subTest(data=data):
                response = self.change(**data)
                self.assertContains(response, 'Choose a wind or a player.')
        self.assertEqual(self.night.dealer_seat, 1)
        self.assertEqual(self.night.round_wind, 'east')

    def test_only_the_host_can_change_it(self):
        """Anyone else is sent back with a message."""
        self.client.force_login(self.other)
        response = self.change(dealer_seat='3')
        self.assertContains(response, 'Only the host can change the round.')
        self.assertEqual(self.night.dealer_seat, 1)


class GuideTests(TestCase):
    """The hand guide."""

    def test_it_works_without_logging_in(self):
        """Every hand shows its name, its fan and its tiles."""
        page = self.client.get('/hands/guide/')
        for hand in PATTERNS:
            with self.subTest(hand=hand['code']):
                self.assertContains(page, hand['name_zh'])
                self.assertContains(page, hand['name_en'])
        tiles = sum(len(hand['tiles'].split()) for hand in PATTERNS)
        self.assertContains(page, 'images/tiles/', count=tiles)

    def test_examples_are_possible_hands(self):
        """There are 14 tiles, plus one for each Kong, and never 5 alike."""
        for hand in PATTERNS:
            with self.subTest(hand=hand['code']):
                tiles = hand['tiles'].split()
                expected = 18 if hand['code'] == 'four_kongs' else 14
                self.assertEqual(len(tiles), expected)
                self.assertLessEqual(max(map(tiles.count, tiles)), 4)
