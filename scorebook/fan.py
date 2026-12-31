"""Counts the fan in a winning hand.

The patterns and values come from the original ChingFan calculator, in
docs/prototype/src/mahjong-calculator.ts. A tile is known by its code,
such as '1w' or 'east', the same as in the Tile table.
"""

from collections import Counter

SUITED = [f'{number}{suit}' for suit in 'wdb' for number in range(1, 10)]
WINDS = ['east', 'south', 'west', 'north']
DRAGONS = ['red', 'green', 'white']
HONOURS = WINDS + DRAGONS
FLOWERS = ['f1', 'f2', 'f3', 'f4']
SEASONS = ['s1', 's2', 's3', 's4']
BONUS = FLOWERS + SEASONS
ALL_TILES = SUITED + HONOURS + BONUS

ENDS = [code for code in SUITED if code[0] in '19']
ORPHANS = ENDS + HONOURS
MAX_FAN = 13

NAMES = {
    'east': ('東', 'East'), 'south': ('南', 'South'),
    'west': ('西', 'West'), 'north': ('北', 'North'),
    'red': ('紅中', 'Red Dragon'), 'green': ('青發', 'Green Dragon'),
    'white': ('白板', 'White Dragon'),
    'f1': ('梅', 'Plum'), 'f2': ('蘭', 'Orchid'),
    'f3': ('菊', 'Chrysanthemum'), 'f4': ('竹', 'Bamboo'),
    's1': ('春', 'Spring'), 's2': ('夏', 'Summer'),
    's3': ('秋', 'Autumn'), 's4': ('冬', 'Winter'),
}

# Things a photo can't show, so the host has to say.
EXTRAS = {
    'concealed': ('門前清', 'Concealed hand', 1),
    'rob': ('搶槓', 'Robbed a kong', 1),
    'bloom': ('槓上開花', 'Won on a kong tile', 1),
    'last': ('海底撈月', 'Won on the last tile', 1),
    'heaven': ('天胡', 'Won on the first draw', 13),
    'earth': ('地胡', 'Won in the first round', 13),
}


def tidy(codes):
    """Keep real tiles only, in set order, and never too many of one."""
    counts = Counter(codes)
    return [
        code
        for code in ALL_TILES
        for _ in range(min(counts[code], 1 if code in BONUS else 4))
    ]


def possible_extras(self_drawn, is_dealer):
    """The extras that could have happened with this kind of win."""
    possible = ['concealed']
    possible += ['bloom', 'last'] if self_drawn else ['rob']
    if is_dealer and self_drawn:
        possible.append('heaven')
    if not is_dealer:
        possible.append('earth')
    return possible


def split_sets(counts, sets_left):
    """Every way to make exactly this many sets, using every tile.

    Each set is a pair of its kind and its first tile.
    """
    first = next((code for code in ALL_TILES if counts[code]), None)
    if first is None or sets_left == 0:
        return [[]] if first is None and sets_left == 0 else []
    options = []
    if counts[first] >= 3:
        options.append(('pung', [first] * 3))
    if counts[first] == 4:
        options.append(('kong', [first] * 4))
    if first in SUITED and first[0] < '8':
        number, suit = int(first[0]), first[1]
        options.append(
            ('chow', [f'{number + step}{suit}' for step in range(3)])
        )
    ways = []
    for kind, used in options:
        rest = counts - Counter(used)
        if rest.total() == counts.total() - len(used):
            for way in split_sets(rest, sets_left - 1):
                ways.append([(kind, first), *way])
    return ways


def flower_patterns(flowers, seat):
    """The fan for flowers and seasons."""
    if not flowers:
        return []
    found = []
    for code in flowers:
        if code[1] == str(WINDS.index(seat) + 1):
            zh, en = NAMES[code]
            found.append((f'正花 {zh}', f'Own flower: {en}', 1))
    if set(FLOWERS) <= set(flowers):
        found.append(('一台花 梅蘭菊竹', 'All four flowers', 2))
    if set(SEASONS) <= set(flowers):
        found.append(('一台花 春夏秋冬', 'All four seasons', 2))
    if len(flowers) == 7:
        found.append(('七隻花', 'Seven flowers', 13))
    if len(flowers) == 8:
        found.append(('八隻花', 'Eight flowers', 13))
    return found


def honour_patterns(pungs, eye, seat, round_wind):
    """The fan for winds and dragons. Big patterns replace single ones."""
    found = []
    winds = [code for code in pungs if code in WINDS]
    if len(winds) == 4:
        found.append(('大四喜', 'Great Four Winds', 13))
    elif len(winds) == 3 and eye in WINDS:
        found.append(('小四喜', 'Small Four Winds', 10))
    else:
        for code in winds:
            zh, en = NAMES[code]
            if code == seat:
                found.append((f'門風 {zh}', f'Seat wind: {en}', 1))
            if code == round_wind:
                found.append((f'圈風 {zh}', f'Round wind: {en}', 1))
    dragons = [code for code in pungs if code in DRAGONS]
    if len(dragons) == 3:
        found.append(('大三元', 'Great Three Dragons', 8))
    elif len(dragons) == 2 and eye in DRAGONS:
        found.append(('小三元', 'Small Three Dragons', 5))
    else:
        found += [(*NAMES[code], 1) for code in dragons]
    return found


def set_patterns(sets, eye, tiles, concealed, self_drawn):
    """The fan for the shape and the suits of a hand."""
    found = []
    kinds = [kind for kind, _ in sets]
    all_pungs = 'chow' not in kinds
    suits = {code[1] for code in tiles if code in SUITED}
    has_honours = any(code in HONOURS for code in tiles)
    counts = Counter(code[0] for code in tiles)
    nine_gates = (
        concealed
        and len(suits) == 1
        and not has_honours
        and len(tiles) == 14
        and all(
            counts[str(number)] >= (3 if number in (1, 9) else 1)
            for number in range(1, 10)
        )
    )
    four_kongs = kinds == ['kong'] * 4
    four_concealed = all_pungs and concealed and self_drawn
    if nine_gates:
        found.append(('九子連環', 'Nine Gates', 13))
    if four_kongs:
        found.append(('十八羅漢', 'Four Kongs', 13))
    if four_concealed:
        found.append(('坎坎胡', 'Four Concealed Pungs', 8))

    # Only one of these can count, and the first three include All Pungs.
    includes_pungs = True
    if not suits:
        found.append(('字一色', 'All Honours', 13))
    elif all_pungs and all(code in ENDS for code in tiles):
        found.append(('清老頭', 'All Terminals', 13))
    elif all_pungs and all(code in ORPHANS for code in tiles):
        found.append(('混老頭', 'Mixed Terminals', 6))
    else:
        includes_pungs = four_kongs or four_concealed
        if len(suits) == 1 and has_honours:
            found.append(('混一色', 'Mixed One Suit', 3))
        elif len(suits) == 1 and not nine_gates:
            found.append(('清一色', 'All One Suit', 7))
    if all_pungs and not includes_pungs:
        found.append(('對對胡', 'All Pungs', 3))
    elif kinds == ['chow'] * 4 and eye in SUITED:
        found.append(('平胡', 'Common Hand', 1))
    if concealed and not (four_concealed or nine_gates):
        found.append(EXTRAS['concealed'])
    return found


def count_fan(codes, seat, round_wind, self_drawn, extras=()):
    """Find the best score for these tiles.

    Gives the total and the patterns that made it, or nothing if the
    tiles are not a winning hand.
    """
    codes = tidy(codes)
    flowers = [code for code in codes if code in BONUS]
    tiles = [code for code in codes if code not in BONUS]
    counts = Counter(tiles)

    if len(tiles) == 14 and set(tiles) == set(ORPHANS):
        return add_up([
            ('十三幺', 'Thirteen Orphans', 13),
            *flower_patterns(flowers, seat),
        ])

    always = [EXTRAS[e] for e in EXTRAS if e in extras and e != 'concealed']
    if self_drawn:
        always.append(('自摸', 'Self-drawn', 1))
    if flowers:
        always += flower_patterns(flowers, seat)
    else:
        always.append(('無花', 'No flowers', 1))

    best = None
    for eye in counts:
        if counts[eye] < 2:
            continue
        for sets in split_sets(counts - Counter([eye] * 2), 4):
            pungs = [first for kind, first in sets if kind != 'chow']
            score = add_up([
                *honour_patterns(pungs, eye, seat, round_wind),
                *set_patterns(
                    sets, eye, tiles, 'concealed' in extras, self_drawn
                ),
                *always,
            ])
            if best is None or score['sum'] > best['sum']:
                best = score
    return best


def add_up(patterns):
    """Add up the patterns, and stop at the most a hand can score."""
    total = sum(fan for _, _, fan in patterns)
    return {
        'sum': total,
        'total': min(total, MAX_FAN),
        'patterns': [
            {'zh': zh, 'en': en, 'fan': fan} for zh, en, fan in patterns
        ],
    }
