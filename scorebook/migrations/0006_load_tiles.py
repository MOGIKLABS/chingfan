"""Fill the Tile table with the 42 tiles.

It runs once, along with the other migrations, on a laptop and on the
live site. Names can be changed later in the admin panel.
"""

from django.db import migrations

# Code, suit, number, English name, Chinese name, photo.
# The season tiles only show a number. Their names follow the usual order.
TILES = [
    ('1w', 'characters', 1, '1 Character', '一萬',
     'characters-1.png'),
    ('2w', 'characters', 2, '2 Character', '二萬',
     'characters-2.png'),
    ('3w', 'characters', 3, '3 Character', '三萬',
     'characters-3.png'),
    ('4w', 'characters', 4, '4 Character', '四萬',
     'characters-4.png'),
    ('5w', 'characters', 5, '5 Character', '伍萬',
     'characters-5.png'),
    ('6w', 'characters', 6, '6 Character', '六萬',
     'characters-6.png'),
    ('7w', 'characters', 7, '7 Character', '七萬',
     'characters-7.png'),
    ('8w', 'characters', 8, '8 Character', '八萬',
     'characters-8.png'),
    ('9w', 'characters', 9, '9 Character', '九萬',
     'characters-9.png'),
    ('1d', 'dots', 1, '1 Dot', '一筒',
     'dots-1.png'),
    ('2d', 'dots', 2, '2 Dot', '二筒',
     'dots-2.png'),
    ('3d', 'dots', 3, '3 Dot', '三筒',
     'dots-3.png'),
    ('4d', 'dots', 4, '4 Dot', '四筒',
     'dots-4.png'),
    ('5d', 'dots', 5, '5 Dot', '五筒',
     'dots-5.png'),
    ('6d', 'dots', 6, '6 Dot', '六筒',
     'dots-6.png'),
    ('7d', 'dots', 7, '7 Dot', '七筒',
     'dots-7.png'),
    ('8d', 'dots', 8, '8 Dot', '八筒',
     'dots-8.png'),
    ('9d', 'dots', 9, '9 Dot', '九筒',
     'dots-9.png'),
    ('1b', 'bamboo', 1, '1 Bamboo', '一索',
     'bamboo-1.png'),
    ('2b', 'bamboo', 2, '2 Bamboo', '二索',
     'bamboo-2.png'),
    ('3b', 'bamboo', 3, '3 Bamboo', '三索',
     'bamboo-3.png'),
    ('4b', 'bamboo', 4, '4 Bamboo', '四索',
     'bamboo-4.png'),
    ('5b', 'bamboo', 5, '5 Bamboo', '五索',
     'bamboo-5.png'),
    ('6b', 'bamboo', 6, '6 Bamboo', '六索',
     'bamboo-6.png'),
    ('7b', 'bamboo', 7, '7 Bamboo', '七索',
     'bamboo-7.png'),
    ('8b', 'bamboo', 8, '8 Bamboo', '八索',
     'bamboo-8.png'),
    ('9b', 'bamboo', 9, '9 Bamboo', '九索',
     'bamboo-9.png'),
    ('east', 'winds', None, 'East Wind', '東風',
     'wind-east.png'),
    ('south', 'winds', None, 'South Wind', '南風',
     'wind-south.png'),
    ('west', 'winds', None, 'West Wind', '西風',
     'wind-west.png'),
    ('north', 'winds', None, 'North Wind', '北風',
     'wind-north.png'),
    ('red', 'dragons', None, 'Red Dragon', '紅中',
     'dragon-red.png'),
    ('green', 'dragons', None, 'Green Dragon', '青發',
     'dragon-green.png'),
    ('white', 'dragons', None, 'White Dragon', '白板',
     'dragon-white.png'),
    ('f1', 'flowers', 1, 'Plum', '梅',
     'flower-1-plum.png'),
    ('f2', 'flowers', 2, 'Orchid', '蘭',
     'flower-2-orchid.png'),
    ('f3', 'flowers', 3, 'Chrysanthemum', '菊',
     'flower-3-chrysanthemum.png'),
    ('f4', 'flowers', 4, 'Bamboo', '竹',
     'flower-4-bamboo.png'),
    ('s1', 'seasons', 1, 'Spring', '春',
     'season-1-spring.png'),
    ('s2', 'seasons', 2, 'Summer', '夏',
     'season-2-summer.png'),
    ('s3', 'seasons', 3, 'Autumn', '秋',
     'season-3-autumn.png'),
    ('s4', 'seasons', 4, 'Winter', '冬',
     'season-4-winter.png'),
]


def load_tiles(apps, schema_editor):
    """Add one row for each tile."""
    Tile = apps.get_model('scorebook', 'Tile')
    Tile.objects.bulk_create(
        Tile(
            code=code,
            suit=suit,
            number=number,
            name_en=name_en,
            name_zh=name_zh,
            photo=photo,
        )
        for code, suit, number, name_en, name_zh, photo in TILES
    )


def remove_tiles(apps, schema_editor):
    """Take the tiles out again if this migration is undone."""
    apps.get_model('scorebook', 'Tile').objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('scorebook', '0005_tile'),
    ]

    operations = [
        migrations.RunPython(load_tiles, remove_tiles),
    ]
