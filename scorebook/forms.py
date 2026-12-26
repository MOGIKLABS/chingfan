"""Forms for the scorebook."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from django.utils import timezone

from .models import GameNight, HouseRules, Player, Wind


class RegisterForm(UserCreationForm):
    """Create an account with just a username and a password."""

    def __init__(self, *args, **kwargs):
        """Use short, plain labels."""
        super().__init__(*args, **kwargs)
        self.fields['username'].label = '用戶名 Username'
        self.fields['username'].help_text = 'Letters and numbers, no spaces.'
        self.fields['password1'].label = '密碼 Password'
        self.fields['password1'].help_text = (
            'At least 8 characters. Not only numbers, and nothing too common.'
        )
        self.fields['password2'].label = '再打一次密碼 Password again'
        self.fields['password2'].help_text = ''


class LogInForm(AuthenticationForm):
    """Log in with a username and password."""

    def __init__(self, *args, **kwargs):
        """Use short, plain labels."""
        super().__init__(*args, **kwargs)
        self.fields['username'].label = '用戶名 Username'
        self.fields['password'].label = '密碼 Password'


class NightForm(forms.ModelForm):
    """Start or edit a game night, with its four players."""

    class Meta:
        model = GameNight
        fields = ['title', 'date']
        labels = {'title': '牌局名 Name', 'date': '日期 Date'}
        widgets = {
            'title': forms.TextInput(attrs={'autocomplete': 'off'}),
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }

    def __init__(self, *args, **kwargs):
        """Add one box per seat, filled in if the night already exists."""
        super().__init__(*args, **kwargs)
        self.fields['date'].initial = timezone.localdate
        names = {}
        if self.instance.pk:
            names = {p.seat: p.name for p in self.instance.players.all()}
        for seat, wind in enumerate(Wind, start=1):
            self.fields[f'player{seat}'] = forms.CharField(
                label=wind.label,
                max_length=30,
                initial=names.get(seat, ''),
                widget=forms.TextInput(attrs={'autocomplete': 'off'}),
            )

    def night_fields(self):
        """The name and date boxes."""
        return [self['title'], self['date']]

    def player_fields(self):
        """The four player boxes, each with the wind for its tile."""
        return [
            (wind.label[0], self[f'player{seat}'])
            for seat, wind in enumerate(Wind, start=1)
        ]

    def clean(self):
        """Refuse the same name twice, ignoring capital letters."""
        data = super().clean()
        seen = set()
        for seat in range(1, 5):
            name = data.get(f'player{seat}', '')
            if name and name.casefold() in seen:
                self.add_error(
                    f'player{seat}', f'{name} is already at the table.'
                )
            seen.add(name.casefold())
        return data

    @transaction.atomic
    def save(self, commit=True):
        """Save the night, then its players."""
        night = super().save()
        names = {s: self.cleaned_data[f'player{s}'] for s in range(1, 5)}
        spare = {p.name.casefold(): p for p in night.players.all()}
        seats = {}
        # Someone who only changed seat keeps their own money and hands.
        for seat, name in names.items():
            if name.casefold() in spare:
                seats[seat] = spare.pop(name.casefold())
        # Any other new name is a correction to whoever is left over.
        spare = sorted(spare.values(), key=lambda p: p.seat)
        for seat in names:
            if seat not in seats:
                same = [p for p in spare if p.seat == seat]
                player = (same or spare or [Player(night=night)])[0]
                if player in spare:
                    spare.remove(player)
                seats[seat] = player
        # Clear every seat and name first, so two players can swap.
        for seat, player in seats.items():
            if player.pk:
                player.seat, player.name = seat + 10, f'(moving {seat})'
                player.save()
        for seat, player in seats.items():
            player.seat, player.name = seat, names[seat]
            player.save()
        return night


class MoneyForm(forms.ModelForm):
    """One player's money: at the start, added, and left at the end."""

    class Meta:
        model = Player
        fields = ['start_money', 'top_up', 'end_money']
        labels = {
            'start_money': '開始 Start',
            'top_up': '加錢 Top up',
            'end_money': '剩低 Left',
        }

    def __init__(self, *args, **kwargs):
        """Bring up the number keyboard on phones."""
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['inputmode'] = 'decimal'

    def clean_top_up(self):
        """An empty top up box means nothing was added."""
        return self.cleaned_data['top_up'] or 0

    def clean(self):
        """There is nothing to compare without a starting amount."""
        data = super().clean()
        if (
            data.get('end_money') is not None
            and 'start_money' not in self.errors
            and data.get('start_money') is None
        ):
            self.add_error('start_money', 'Fill in the start too.')
        return data


MoneyFormSet = forms.modelformset_factory(Player, form=MoneyForm, extra=0)


class HouseRulesForm(forms.ModelForm):
    """Set the prices for each kind of hand."""

    class Meta:
        model = HouseRules
        exclude = ['user']
        labels = {
            **dict.fromkeys(
                ['minimum_fan', 'middle_fan', 'top_fan'], '幾多番起 From fan'
            ),
            **dict.fromkeys(
                ['low_discarder', 'middle_discarder', 'top_discarder'],
                '出銃 Discarder £',
            ),
            **dict.fromkeys(
                ['low_others', 'middle_others', 'top_others'],
                '其他人 Others £',
            ),
            'self_draw': '自摸 Self-draw, each pays £',
            'false_win': '詐糊 False win, they pay £',
        }

    def __init__(self, *args, **kwargs):
        """Bring up the number keyboard on phones."""
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['inputmode'] = 'decimal'

    def levels(self):
        """The nine boxes, in three groups of three."""
        return [
            ('細牌 Small hands', [
                self['minimum_fan'],
                self['low_discarder'],
                self['low_others'],
            ]),
            ('中牌 Middle hands', [
                self['middle_fan'],
                self['middle_discarder'],
                self['middle_others'],
            ]),
            ('大牌 Big hands', [
                self['top_fan'],
                self['top_discarder'],
                self['top_others'],
            ]),
        ]

    def single_fields(self):
        """The two prices that don't depend on the fan."""
        return [self['self_draw'], self['false_win']]

    def clean(self):
        """The levels must go up, and the discarder can't pay less."""
        data = super().clean()
        for lower, higher in [
            ('minimum_fan', 'middle_fan'), ('middle_fan', 'top_fan')
        ]:
            if data.get(lower) and data.get(higher):
                if data[higher] <= data[lower]:
                    self.add_error(
                        higher, f'This must be more than {data[lower]} fan.'
                    )
        for level in ['low', 'middle', 'top']:
            discarder = data.get(f'{level}_discarder')
            others = data.get(f'{level}_others')
            if discarder is not None and others is not None:
                if others > discarder:
                    self.add_error(
                        f'{level}_others',
                        "Others can't pay more than the discarder.",
                    )
        return data
