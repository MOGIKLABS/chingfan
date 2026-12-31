"""Automated tests for counting fan and reading photos.

Google Gemini is never contacted here. A stand-in gives the answers.
"""

import io
import json
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from google.genai import errors
from PIL import Image

from .fan import ALL_TILES, count_fan, tidy
from .models import GameNight, Hand, PhotoScan, Player, Tile

# All Pungs, Mixed One Suit and a Red Dragon pung.
PUNGS = '2w 2w 2w 5w 5w 5w 8w 8w 8w red red red 9w 9w'.split()


class FanTests(SimpleTestCase):
    """The fan for a set of tiles."""

    def names(self, tiles, *extras, self_drawn=False, wind='east'):
        """The English names of the patterns, for a player sitting North."""
        score = count_fan(tiles.split(), 'north', wind, self_drawn, extras)
        return score and [p['en'] for p in score['patterns']]

    def test_each_pattern(self):
        """One example hand for each pattern."""
        for tiles, expected in [
            ('1w 2w 3w 4d 5d 6d 7b 8b 9b 2w 3w 4w 5b 5b', ['Common Hand']),
            ('3w 3w 3w 6d 6d 6d 8b 8b 8b 2d 2d 2d 9b 9b', ['All Pungs']),
            ('1w 2w 3w 5w 6w 7w 9w 9w 9w south south south red red',
             ['Mixed One Suit']),
            ('1d 2d 3d 4d 5d 6d 7d 8d 9d 2d 2d 2d 5d 5d', ['All One Suit']),
            ('red red red green green green white white 2b 3b 4b 8d 8d 8d',
             ['Small Three Dragons']),
            ('red red red green green green white white white 1w 2w 3w 9d 9d',
             ['Great Three Dragons']),
            ('1w 1w 1w 9d 9d 9d 1b 1b 1b south south south red red',
             ['Mixed Terminals']),
            ('1w 1w 1w 9w 9w 9w 1d 1d 1d 9d 9d 9d 1b 1b', ['All Terminals']),
            ('1w 9w 1d 9d 1b 9b east south west north red green white white',
             ['Thirteen Orphans']),
            ('3w 3w 3w 3w 6d 6d 6d 6d 8b 8b 8b 8b 1b 1b 1b 1b 2d 2d',
             ['Four Kongs']),
        ]:
            with self.subTest(expected=expected):
                names = self.names(tiles + ' f1')
                self.assertEqual(names, expected)

    def test_all_honours_with_the_red_dragon(self):
        """The original app mistook the Red Dragon for a Dots tile."""
        tiles = 'red red red west west west south south south'
        names = self.names(tiles + ' green green green east east f1')
        self.assertIn('All Honours', names)

    def test_seat_and_round_wind(self):
        """One wind can count twice."""
        tiles = 'north north north 1w 2w 3w 4d 5d 6d 7b 8b 9b 5b 5b f1'
        self.assertEqual(
            self.names(tiles, wind='north'),
            ['Seat wind: North', 'Round wind: North'],
        )

    def test_the_best_way_to_split_the_tiles_wins(self):
        """Three runs or three pungs: the pungs score more."""
        names = self.names('2w 2w 2w 3w 3w 3w 4w 4w 4w 7d 7d 7d 9b 9b f1')
        self.assertEqual(names, ['All Pungs'])

    def test_flowers(self):
        """North's own flower and season are the fourth ones."""
        tiles = '1w 2w 3w 4d 5d 6d 7b 8b 9b 2w 2w 2w 5b 5b '
        self.assertEqual(self.names(tiles), ['No flowers'])
        self.assertEqual(self.names(tiles + 'f1'), [])
        self.assertEqual(
            self.names(tiles + 'f4 s4'),
            ['Own flower: Bamboo', 'Own flower: Winter'],
        )

    def test_it_stops_at_13(self):
        """However much there is, 13 is the most."""
        tiles = ['east'] * 3 + ['south'] * 3 + ['west'] * 3 + ['north'] * 3
        score = count_fan([*tiles, 'red', 'red'], 'east', 'east', True)
        self.assertEqual(score['total'], 13)

    def test_not_a_winning_hand(self):
        """Loose tiles, too few and too many all score nothing."""
        good = PUNGS
        for tiles in [[], good[:-1], [*good, '1d'], [*good[:-1], '1d']]:
            with self.subTest(tiles=tiles):
                self.assertIsNone(count_fan(tiles, 'east', 'east', False))

    def test_tidy(self):
        """Made-up tiles go, and so does a fifth copy."""
        self.assertEqual(
            tidy(['x', '1w', *['red'] * 6, 'f1', 'f1']),
            ['1w', *['red'] * 4, 'f1'],
        )


class ScanTestCase(TestCase):
    """A night with four players, and a stand-in for Gemini."""

    def setUp(self):
        """A deals. The host is logged in."""
        self.host = get_user_model().objects.create_user('host')
        self.night = GameNight.objects.create(
            title='Test night', date=date(2026, 12, 31), host=self.host
        )
        self.a, self.b, self.c, self.d = [
            Player.objects.create(night=self.night, name=name, seat=seat)
            for seat, name in enumerate('ABCD', start=1)
        ]
        self.new = f'/nights/{self.night.pk}/hands/new/'
        self.answers = {
            'winner': self.a.pk, 'kind': 'discard', 'other': self.b.pk
        }
        self.client.force_login(self.host)

    def open(self, step, **more):
        """Open one of the screens."""
        return self.client.get(
            self.new, {**self.answers, 'step': step, **more}
        )


class TapTests(ScanTestCase):
    """Checking the tiles, and tapping them in without a photo."""

    def test_every_tile_can_be_tapped(self):
        """All 42 are there, each with a small photo that exists."""
        page = self.open('tiles')
        self.assertContains(page, 'aria-label="Add ', count=42)
        for tile in Tile.objects.all():
            self.assertIsNotNone(finders.find(tile.small_path))

    def test_adding_and_taking_out(self):
        """The links change one tile and keep the other answers."""
        page = self.open('tiles', tiles='1w-1w-red')
        steps = page.context['steps']
        taken = parse_qs(steps.hand_tiles[0]['link'][1:])
        self.assertEqual(taken['tiles'], ['1w-red'])
        self.assertEqual(taken['winner'], [str(self.a.pk)])
        self.assertContains(page, '3 tiles so far')

    def test_a_fifth_copy_cannot_be_added(self):
        """The tile fades once all four are used."""
        page = self.open('tiles', tiles='1w-1w-1w-1w')
        self.assertContains(page, '1 Character, all used')

    def test_the_fan_is_worked_out(self):
        """All Pungs, Mixed One Suit, Red Dragon and no flowers."""
        page = self.open('tiles', tiles='-'.join(PUNGS))
        self.assertEqual(page.context['steps'].counted['total'], 8)
        self.assertContains(page, 'Use 8 fan')

    def test_too_few_fan_says_so(self):
        """Nothing to use when it is under the table's minimum."""
        tiles = '1w-2w-3w-4d-5d-6d-7b-8b-9b-2w-3w-4w-5b-5b'
        page = self.open('tiles', tiles=tiles)
        self.assertContains(page, 'This table needs 3 fan')
        self.assertNotContains(page, 'Use 2 fan')

    def test_extras_must_fit_the_win(self):
        """A discard can rob a kong, but can't win on the first draw."""
        page = self.open('tiles', tiles='-'.join(PUNGS), extras='heaven-rob')
        steps = page.context['steps']
        self.assertEqual(steps.extras, ['rob'])
        self.assertEqual(steps.counted['total'], 9)

    def test_saving_keeps_the_tiles(self):
        """The hand has its tiles, and editing brings them back."""
        self.client.post(self.new, {
            **self.answers, 'fan': 8, 'count': 0, 'extras': 'concealed',
            'tiles': '-'.join([*PUNGS, 'f1']),
        })
        hand = Hand.objects.get()
        self.assertEqual(hand.tiles, tidy(PUNGS))
        self.assertEqual(hand.flowers, ['f1'])
        self.assertEqual(hand.extras, ['concealed'])
        page = self.client.get(f'/hands/{hand.pk}/edit/')
        self.assertIn('red-red-red-f1', page.context['steps'].link('tiles'))

    def test_the_winner_comes_first(self):
        """The tile screen can't open before who and how."""
        page = self.client.get(self.new, {'step': 'tiles'})
        self.assertContains(page, 'Who won?')


@override_settings(GEMINI_API_KEY='pretend-key')
class PhotoTests(ScanTestCase):
    """Sending a photo and getting tiles back."""

    def setUp(self):
        """Put a stand-in where Gemini would be."""
        super().setUp()
        patcher = patch('google.genai.Client')
        client = patcher.start().return_value.__enter__.return_value
        self.gemini = client.models.generate_content
        self.addCleanup(patcher.stop)
        self.reply(PUNGS)

    def reply(self, tiles):
        """Choose what Gemini will say."""
        self.gemini.return_value = SimpleNamespace(
            text=json.dumps({'tiles': tiles})
        )

    def photo(self, size=(3000, 1500)):
        """A plain photo that has a location hidden in it."""
        details = Image.Exif()
        details.get_ifd(0x8825)[1] = 'N'
        output = io.BytesIO()
        Image.new('RGB', size, 'green').save(output, 'JPEG', exif=details)
        return SimpleUploadedFile('hand.jpg', output.getvalue())

    def send(self, photo=None, address=None):
        """Send a photo, and follow to the next screen."""
        return self.client.post(
            address or self.new,
            {
                **self.answers, 'step': 'photo',
                'photo': photo or self.photo(),
            },
            follow=True,
        )

    def test_a_photo_fills_in_the_tiles(self):
        """The host lands on the check screen, and nothing is saved."""
        page = self.send()
        self.assertContains(page, 'Found 14 tiles')
        self.assertContains(page, 'Use 8 fan')
        query = parse_qs(urlsplit(page.redirect_chain[0][0]).query)
        self.assertEqual(query['tiles'], ['-'.join(tidy(PUNGS))])
        self.assertEqual(Hand.objects.count(), 0)

    def test_a_photo_can_correct_a_saved_hand(self):
        """The edit screens take photos too."""
        hand = Hand.objects.create(
            night=self.night, winner=self.a, discarder=self.b,
            dealer=self.a, round_wind='east', fan=3,
        )
        page = self.send(address=f'/hands/{hand.pk}/edit/')
        self.assertContains(page, 'Use 8 fan')

    def test_only_a_small_clean_picture_is_sent(self):
        """The location is gone, and Google is asked not to log it."""
        self.send()
        call = self.gemini.call_args.kwargs
        sent = Image.open(io.BytesIO(call['contents'][0].inline_data.data))
        self.assertEqual(sent.size, (2000, 1000))
        self.assertEqual(dict(sent.getexif()), {})
        self.assertIs(call['config'].store, False)
        enum = call['config'].response_json_schema['properties']['tiles']
        self.assertEqual(enum['items']['enum'], ALL_TILES)

    def test_bad_answers_say_so(self):
        """No tiles, nonsense and errors each go back to the photo screen."""
        for problem, expected in [
            ({'return_value': SimpleNamespace(text='{"tiles": []}')},
             'No tiles found'),
            ({'return_value': SimpleNamespace(text=None)},
             'could not be read'),
            ({'side_effect': errors.ClientError(429, {})}, 'is busy'),
            ({'side_effect': errors.ServerError(503, {})}, 'not working'),
        ]:
            with self.subTest(expected=expected):
                self.gemini.configure_mock(**{'side_effect': None, **problem})
                with self.assertLogs('scorebook.scan') if (
                    'No tiles' not in expected
                ) else self.assertNoLogs('scorebook.scan'):
                    page = self.send()
                self.assertContains(page, expected)
                self.assertContains(page, 'Take a photo')

    def test_not_a_photo(self):
        """Other files are refused before Gemini is asked."""
        page = self.send(SimpleUploadedFile('hand.jpg', b'not a photo'))
        self.assertContains(page, 'could not be opened')
        self.gemini.assert_not_called()

    @override_settings(SCANS_PER_PERSON=1)
    def test_daily_limit(self):
        """The second photo is refused, and costs nothing."""
        self.send()
        self.assertContains(self.send(), 'No more photos today')
        self.assertEqual(self.gemini.call_count, 1)
        self.assertEqual(PhotoScan.objects.count(), 1)

    def test_only_the_host_can_scan(self):
        """Someone else can't spend the host's photos."""
        self.client.force_login(get_user_model().objects.create_user('other'))
        self.assertContains(self.send(), 'Only the host can')
        self.gemini.assert_not_called()

    def test_the_key_stays_on_the_server(self):
        """It is not in the page."""
        page = self.open('photo')
        self.assertContains(page, 'type="file"')
        self.assertNotContains(page, 'pretend-key')

    @override_settings(GEMINI_API_KEY='')
    def test_without_a_key(self):
        """The page says so and offers tapping instead."""
        page = self.open('photo')
        self.assertContains(page, 'not switched on yet')
        self.assertNotContains(page, 'type="file"')
        self.assertContains(self.send(), 'not switched on yet')
        self.gemini.assert_not_called()
