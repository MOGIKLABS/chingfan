"""Reads the tiles in a photo, using Google Gemini.

The photo is shrunk, sent to Google, and then forgotten. It is never
saved here, and Google is asked not to log it in the project.
"""

import io
import json
import logging
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from PIL import Image, ImageOps, UnidentifiedImageError

from .fan import ALL_TILES, tidy
from .models import PhotoScan

log = logging.getLogger(__name__)

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 60_000_000
LONG_EDGE = 2000

PROMPT = """
This photo shows one player's winning hand of Hong Kong mahjong.
List every tile that is face up, once for each time it appears, using
these codes:

- 1w to 9w: Characters. A Chinese number above a red 萬. Five may be 伍.
- 1d to 9d: Dots. Count the circles. 1d is one big circle.
- 1b to 9b: Bamboo. Count the sticks. 1b is a bird, not a stick.
- east 東, south 南, west 西, north 北: the winds.
- red 中, green 發, white: the dragons. White is an empty frame, or blank.
- f1 plum, f2 orchid, f3 chrysanthemum, f4 bamboo: the flowers. In this
  set they have a blue 1, 2, 3 or 4 in the corner.
- s1 spring, s2 summer, s3 autumn, s4 winter: the seasons. In this set
  they have a red 一, 二, 三 or 四 in the corner.

Go along each row from left to right, one tile at a time. Tiles may be
sideways or upside down. Report only what you can see. Do not add,
remove or change a tile to make a better hand. If four tiles together
are a kong with some face down, count all four as the tile that shows.
If there are no mahjong tiles, give an empty list.
""".strip()

SCHEMA = {
    'type': 'object',
    'properties': {
        'tiles': {
            'type': 'array',
            'items': {'type': 'string', 'enum': ALL_TILES},
        },
    },
    'required': ['tiles'],
}


class ScanError(Exception):
    """The photo could not be read. The text is safe to show people."""


def is_ready():
    """True once there is a key for Gemini."""
    return bool(settings.GEMINI_API_KEY)


def read_photo(user, upload):
    """Give the codes of the tiles in an uploaded photo."""
    if not is_ready():
        raise ScanError('Photo reading is not switched on yet.')
    if upload is None:
        raise ScanError('Choose a photo first.')
    photo = clean_photo(upload)
    use_one_scan(user)
    codes = tidy(ask_gemini(photo))
    if not codes:
        raise ScanError('No tiles found. Try again, closer and brighter.')
    return codes


def clean_photo(upload):
    """Shrink the photo, and drop hidden details such as the location."""
    if upload.size > MAX_BYTES:
        raise ScanError('That photo is too big. Try a smaller one.')
    try:
        with Image.open(upload, formats=['JPEG', 'PNG', 'WEBP']) as image:
            if image.width * image.height > MAX_PIXELS:
                raise ScanError('That photo is too big. Try a smaller one.')
            image = ImageOps.exif_transpose(image).convert('RGB')
            image.thumbnail((LONG_EDGE, LONG_EDGE))
            # Copy only the picture itself into a new file.
            clean = Image.new('RGB', image.size)
            clean.paste(image)
    except (
        UnidentifiedImageError, Image.DecompressionBombError, OSError,
        SyntaxError, ValueError,
    ) as error:
        raise ScanError(
            'That file could not be opened. Use a JPEG or PNG photo.'
        ) from error
    output = io.BytesIO()
    clean.save(output, 'JPEG', quality=88)
    return output.getvalue()


def use_one_scan(user):
    """Count this scan, and refuse once a daily limit is reached.

    Every scan costs money, and anyone can register.
    """
    recent = PhotoScan.objects.filter(
        created__gt=timezone.now() - timedelta(days=1)
    )
    if (
        recent.filter(user=user).count() >= settings.SCANS_PER_PERSON
        or recent.count() >= settings.SCANS_FOR_EVERYONE
    ):
        raise ScanError('No more photos today. Tap the tiles in instead.')
    PhotoScan.objects.create(user=user)


def ask_gemini(photo):
    """Send the photo to Gemini and give back its list of codes."""
    # Loaded here because it is slow, and only this page needs it.
    import httpx2
    from google import genai
    from google.genai import errors, types

    try:
        with genai.Client(
            api_key=settings.GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=45_000,
                retry_options=types.HttpRetryOptions(attempts=2),
            ),
        ) as client:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=[
                    types.Part.from_bytes(data=photo, mime_type='image/jpeg'),
                    PROMPT,
                ],
                config=types.GenerateContentConfig(
                    response_mime_type='application/json',
                    response_json_schema=SCHEMA,
                    thinking_config=types.ThinkingConfig(
                        thinking_level=types.ThinkingLevel.LOW
                    ),
                    max_output_tokens=8000,
                    # Don't keep the photo in the project's logs.
                    store=False,
                ),
            )
        return json.loads(response.text or '')['tiles']
    except errors.APIError as error:
        log.error('Gemini said %s %s', error.code, error.status)
        if error.code == 429:
            raise ScanError(
                'The photo reader is busy. Wait a minute, then try again.'
            ) from error
        raise ScanError(
            'The photo reader is not working. Tap the tiles in instead.'
        ) from error
    except httpx2.HTTPError as error:
        log.error('Could not reach Gemini: %s', type(error).__name__)
        raise ScanError(
            'Could not reach the photo reader. Try again.'
        ) from error
    except (ValueError, KeyError, TypeError) as error:
        log.error('Gemini gave an answer that could not be read')
        raise ScanError('That photo could not be read. Try again.') from error
