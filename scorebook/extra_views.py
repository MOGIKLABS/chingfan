"""Pages for players' accounts, the round and dealer, and the hand guide."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .extra_forms import SeatAccountsForm
from .models import GameNight, Tile, Wind
from .patterns import PATTERNS
from .views import refuse


@login_required
def night_accounts(request, pk):
    """Let players see a night from their own account. Host only."""
    night = GameNight.objects.filter(pk=pk, host=request.user).first()
    if night is None:
        return refuse(request, 'Only the host can link accounts.')
    form = SeatAccountsForm(request.POST or None, night=night)
    if form.is_valid():
        form.save()
        messages.success(request, '改好咗 Player accounts saved.')
        return redirect('night_table', pk=night.pk)
    return render(
        request,
        'scorebook/night_accounts.html',
        {'night': night, 'form': form},
    )


@login_required
def night_round(request, pk):
    """Change the round wind or the dealer by hand. Host only."""
    night = GameNight.objects.filter(pk=pk, host=request.user).first()
    if night is None:
        return refuse(request, 'Only the host can change the round.')
    if request.method == 'POST':
        wind = request.POST.get('round_wind')
        seat = request.POST.get('dealer_seat')
        if wind in Wind.values:
            night.round_wind = wind
            night.save()
            messages.success(
                request, f'改好咗 It is now the {wind.capitalize()} round.'
            )
        elif seat in ('1', '2', '3', '4'):
            night.dealer_seat = int(seat)
            night.save()
            dealer = night.players.get(seat=night.dealer_seat)
            messages.success(request, f'改好咗 {dealer.name} is now dealer.')
        else:
            messages.error(request, 'Choose a wind or a player.')
        return redirect('night_round', pk=night.pk)
    return render(
        request,
        'scorebook/night_round.html',
        {'night': night, 'winds': Wind.choices},
    )


def hand_guide(request):
    """Every hand with its fan and example tiles. No account needed."""
    # Fetch all the tiles at once, not one at a time.
    tiles = Tile.objects.in_bulk(field_name='code')
    hands = [
        {**hand, 'tiles': [tiles[code] for code in hand['tiles'].split()]}
        for hand in PATTERNS
    ]
    return render(request, 'scorebook/hand_guide.html', {'hands': hands})
