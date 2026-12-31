"""The hands in the guide, carried over from the first ChingFan app.

Each example lists tile codes, which match the code column of the Tile
table.
"""

PATTERNS = [
    {
        'code': 'common', 'name_zh': '平胡', 'name_en': 'Common Hand',
        'fan': 1,
        'about': 'Four Chows (runs of three in one suit) and a pair that '
                 "isn't dragons.",
        'tiles': '1w 2w 3w 4d 5d 6d 7b 8b 9b 2w 3w 4w 5b 5b',
    },
    {
        'code': 'all_pungs', 'name_zh': '對對胡', 'name_en': 'All Pungs',
        'fan': 3,
        'about': 'Four Pungs or Kongs (three or four of the same tile) and '
                 'a pair.',
        'tiles': '3w 3w 3w 6d 6d 6d 8b 8b 8b red red red white white',
    },
    {
        'code': 'mixed_one_suit', 'name_zh': '混一色',
        'name_en': 'Mixed One Suit', 'fan': 3,
        'about': 'One suit only, plus winds or dragons.',
        'tiles': '1w 2w 3w 5w 6w 7w 9w 9w 9w east east east red red',
    },
    {
        'code': 'small_three_dragons', 'name_zh': '小三元',
        'name_en': 'Small Three Dragons', 'fan': 5,
        'about': 'Pungs or Kongs of two dragons, and a pair of the third.',
        'tiles': 'red red red green green green white white '
                 '2b 3b 4b 8d 8d 8d',
    },
    {
        'code': 'mixed_terminals', 'name_zh': '混老頭',
        'name_en': 'Mixed Terminals', 'fan': 6,
        'about': 'Only 1s, 9s, winds and dragons. All Pungs is already '
                 'counted in it.',
        'tiles': '1w 1w 1w 9d 9d 9d 1b 1b 1b east east east red red',
    },
    {
        'code': 'all_one_suit', 'name_zh': '清一色',
        'name_en': 'All One Suit', 'fan': 7,
        'about': 'One suit only, with no winds or dragons.',
        'tiles': '1d 2d 3d 4d 5d 6d 7d 8d 9d 2d 2d 2d 5d 5d',
    },
    {
        'code': 'great_three_dragons', 'name_zh': '大三元',
        'name_en': 'Great Three Dragons', 'fan': 8,
        'about': 'Pungs or Kongs of all three dragons. The single dragon '
                 'Pungs are already counted in it.',
        'tiles': 'red red red green green green white white white '
                 '1w 2w 3w 9d 9d',
    },
    {
        'code': 'four_concealed', 'name_zh': '坎坎胡',
        'name_en': 'Four Concealed Pungs', 'fan': 8,
        'about': 'Four Pungs, all drawn by yourself, and a pair.',
        'tiles': '2w 2w 2w 5d 5d 5d 7b 7b 7b east east east 9d 9d',
    },
    {
        'code': 'small_four_winds', 'name_zh': '小四喜',
        'name_en': 'Small Four Winds', 'fan': 10,
        'about': 'Pungs or Kongs of three winds, and a pair of the fourth.',
        'tiles': 'east east east south south south west west west '
                 'north north 9w 9w 9w',
    },
    {
        'code': 'great_four_winds', 'name_zh': '大四喜',
        'name_en': 'Great Four Winds', 'fan': 13,
        'about': 'Pungs or Kongs of all four winds, and any pair.',
        'tiles': 'east east east south south south west west west '
                 'north north north 5d 5d',
    },
    {
        'code': 'all_honors', 'name_zh': '字一色', 'name_en': 'All Honours',
        'fan': 13,
        'about': 'Only winds and dragons.',
        'tiles': 'east east east south south south west west west '
                 'red red red white white',
    },
    {
        'code': 'all_terminals', 'name_zh': '清老頭',
        'name_en': 'All Terminals', 'fan': 13,
        'about': 'Only 1s and 9s.',
        'tiles': '1w 1w 1w 9w 9w 9w 1d 1d 1d 9d 9d 9d 1b 1b',
    },
    {
        'code': 'thirteen_orphans', 'name_zh': '十三幺',
        'name_en': 'Thirteen Orphans', 'fan': 13,
        'about': 'One of every 1, 9, wind and dragon, plus one more of any '
                 'of them.',
        'tiles': '1w 9w 1d 9d 1b 9b east south west north red green '
                 'white white',
    },
    {
        'code': 'nine_gates', 'name_zh': '九子連環', 'name_en': 'Nine Gates',
        'fan': 13,
        'about': 'A concealed 1112345678999 in one suit, plus one more tile '
                 'of that suit.',
        'tiles': '1w 1w 1w 2w 3w 4w 5w 6w 7w 8w 9w 9w 9w 5w',
    },
    {
        'code': 'four_kongs', 'name_zh': '十八羅漢', 'name_en': 'Four Kongs',
        'fan': 13,
        'about': 'Four Kongs and a pair, 18 tiles in all.',
        'tiles': '3w 3w 3w 3w 6d 6d 6d 6d 8b 8b 8b 8b red red red red 2d 2d',
    },
]
