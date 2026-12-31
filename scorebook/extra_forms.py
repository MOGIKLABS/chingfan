"""The form for linking accounts to seats."""

from django import forms
from django.contrib.auth import get_user_model


class SeatAccountsForm(forms.Form):
    """One box per player, for the username they log in with."""

    def __init__(self, *args, night, **kwargs):
        """Add a box for each player, filled in if they have an account."""
        super().__init__(*args, **kwargs)
        self.players = list(night.players.select_related('account'))
        for player in self.players:
            self.fields[f'seat{player.seat}'] = forms.CharField(
                label=player.name,
                required=False,
                max_length=150,
                initial=player.account.username if player.account else '',
                widget=forms.TextInput(
                    attrs={'autocomplete': 'off', 'autocapitalize': 'none'}
                ),
            )

    def rows(self):
        """Each player with their box, so the page can show their tile."""
        return [(p, self[f'seat{p.seat}']) for p in self.players]

    def clean(self):
        """Every username must be real, and used for one seat only."""
        data = super().clean()
        users = get_user_model().objects
        self.accounts = {}
        for player in self.players:
            box = f'seat{player.seat}'
            name = data.get(box)
            if not name:
                self.accounts[player] = None
                continue
            account = users.filter(username=name).first()
            if account is None:
                self.add_error(
                    box,
                    f'Nobody has registered as {name}. Check the spelling '
                    'and capital letters.',
                )
            elif account in self.accounts.values():
                self.add_error(box, f'{name} already has a seat.')
            else:
                self.accounts[player] = account
        return data

    def save(self):
        """Link each player to their account, or unlink an empty box."""
        for player, account in self.accounts.items():
            player.account = account
            player.save()
