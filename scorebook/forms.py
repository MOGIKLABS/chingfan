"""Forms for the scorebook."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from django.utils import timezone

from .models import GameNight, Player, Wind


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
        # Clear the old names first, so two players can swap seats.
        for player in night.players.all():
            player.name = f'(seat {player.seat})'
            player.save()
        for seat in range(1, 5):
            Player.objects.update_or_create(
                night=night,
                seat=seat,
                defaults={'name': self.cleaned_data[f'player{seat}']},
            )
        return night
