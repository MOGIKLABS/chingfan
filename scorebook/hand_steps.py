"""The questions for recording a hand, one per screen.

The answers so far travel in the page address, so going back a step
never loses them, and nothing is saved until the last screen.
"""

from urllib.parse import urlencode


class HandSteps:
    """Works out which question to ask, and what each button does."""

    titles = {
        'who': ('邊個食糊？', 'Who won?'),
        'how': ('點食？', 'How?'),
        'caller': ('邊個詐糊？', 'Who called it wrongly?'),
        'fan': ('幾多番？', 'How many fan?'),
        'result': ('邊個畀幾多', 'Who pays what'),
    }

    def __init__(self, hand, data):
        """Read the answers so far from the page address or the form."""
        self.hand = hand
        self.night = hand.night
        self.players = {str(p.pk): p for p in self.night.players.all()}
        self.fans = [str(n) for n in range(self.night.minimum_fan, 14)]
        self.answers = self.read(data)
        self.step = self.choose_step(data.get('step'))
        self.zh, self.en = self.titles[self.step]

    @staticmethod
    def saved_answers(hand):
        """Turn a saved hand back into answers, for editing."""
        kind = 'self'
        if hand.discarder_id:
            kind = 'false' if hand.false_win else 'discard'
        return {
            'winner': str(hand.winner_id),
            'kind': kind,
            'other': str(hand.discarder_id),
            'fan': str(hand.fan),
        }

    def read(self, data):
        """Keep only the answers that make sense at this table."""
        winner, kind = data.get('winner'), data.get('kind')
        other, fan = data.get('other'), data.get('fan')
        answers = {}
        if winner in self.players:
            answers['winner'] = winner
        if other in self.players and other != winner:
            answers['other'] = other
        if kind in ('self', 'false') or (
            kind == 'discard' and 'other' in answers
        ):
            answers['kind'] = kind
        if fan in self.fans:
            answers['fan'] = fan
        return answers

    @property
    def path(self):
        """The screens needed for these answers, in order."""
        last = 'caller' if self.answers.get('kind') == 'false' else 'fan'
        return ['who', 'how', last, 'result']

    def is_answered(self, step):
        """True once there is an answer for this screen."""
        key = {
            'who': 'winner', 'how': 'kind', 'caller': 'other', 'fan': 'fan'
        }
        return key[step] in self.answers

    @property
    def complete(self):
        """True when every question has an answer."""
        return all(self.is_answered(step) for step in self.path[:-1])

    def choose_step(self, wanted):
        """The screen asked for, but never past an unanswered question."""
        for step in self.path[:-1]:
            if step == wanted or not self.is_answered(step):
                return step
        return 'result'

    def link(self, step, **changes):
        """An address with the answers so far, plus any new ones."""
        return '?' + urlencode({**self.answers, **changes, 'step': step})

    @property
    def number(self):
        """Which screen this is, counting from 1."""
        return self.path.index(self.step) + 1

    @property
    def back(self):
        """The address of the screen before, or nothing on the first."""
        if self.step == 'who':
            return None
        return self.link(self.path[self.number - 2])

    @property
    def player_choices(self):
        """One button per player who could be the answer."""
        winner = self.answers.get('winner')
        choices = []
        for pk, player in self.players.items():
            if self.step == 'who':
                link = self.link('how', winner=pk)
                chosen = pk == winner
            elif pk == winner:
                continue
            else:
                kind, following = 'discard', 'fan'
                if self.step == 'caller':
                    kind, following = 'false', 'result'
                link = self.link(following, kind=kind, other=pk)
                chosen = (
                    self.answers.get('kind') == kind
                    and self.answers.get('other') == pk
                )
            choices.append({'player': player, 'link': link, 'chosen': chosen})
        return choices

    @property
    def self_draw(self):
        """The button for a self-drawn win."""
        return {
            'link': self.link('fan', kind='self'),
            'chosen': self.answers.get('kind') == 'self',
        }

    @property
    def false_win(self):
        """The button for when someone called a win by mistake."""
        return {
            'link': self.link('caller', kind='false'),
            'chosen': self.answers.get('kind') == 'false',
        }

    @property
    def fan_choices(self):
        """One button for each possible number of fan."""
        return [
            {
                'fan': fan,
                'link': self.link('result', fan=fan),
                'chosen': self.answers.get('fan') == fan,
            }
            for fan in self.fans
        ]

    def fill_in(self):
        """Put the answers into the hand. This doesn't save it."""
        kind = self.answers['kind']
        self.hand.winner = self.players[self.answers['winner']]
        self.hand.discarder = None
        if kind != 'self':
            self.hand.discarder = self.players[self.answers['other']]
        self.hand.false_win = kind == 'false'
        self.hand.fan = 0 if kind == 'false' else int(self.answers['fan'])
        return self.hand

    @property
    def results(self):
        """Each player with what they get or pay, for the last screen."""
        payments = self.fill_in().payments
        return [
            {'player': player, 'amount': payments[player.pk]}
            for player in self.players.values()
        ]
