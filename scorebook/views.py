"""What each page does."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db.models import Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    HouseRulesForm,
    LogInForm,
    MoneyFormSet,
    NightForm,
    RegisterForm,
)
from .hand_steps import HandSteps
from .models import GameNight, Hand, HouseRules, Player
from .scan import ScanError, is_ready, read_photo


def nights_for(user):
    """The nights this person hosts or plays in."""
    return GameNight.objects.filter(
        Q(host=user) | Q(players__account=user)
    ).distinct()


def rules_for(user):
    """This person's house rules, or the usual prices if they have none."""
    return HouseRules.objects.filter(user=user).first() or HouseRules(
        user=user
    )


def running_totals(user):
    """What each name has won or lost over all the nights this user hosted."""
    totals = {}
    for player in Player.objects.filter(night__host=user).order_by('night'):
        if player.money_change is not None:
            row = totals.setdefault(
                player.name.casefold(), {'name': player.name, 'total': 0}
            )
            row['total'] += player.money_change
    return sorted(totals.values(), key=lambda row: -row['total'])


def refuse(request, text):
    """Say why not, and go back to the list of nights."""
    messages.error(request, text)
    return redirect('home')


@login_required
def home(request):
    """The first page people see once they are logged in."""
    nights = nights_for(request.user).prefetch_related('players')
    return render(
        request,
        'scorebook/home.html',
        {'nights': nights, 'totals': running_totals(request.user)},
    )


def register(request):
    """Create an account, then log the new person straight in."""
    if request.user.is_authenticated:
        return redirect('home')
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'歡迎 Welcome, {user.username}!')
        return redirect('home')
    return render(request, 'scorebook/register.html', {'form': form})


class LogIn(LoginView):
    """Log in, and say hello."""

    template_name = 'scorebook/login.html'
    authentication_form = LogInForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        """Add a message once the username and password are right."""
        name = form.get_user().username
        messages.success(self.request, f'歡迎返嚟 Welcome back, {name}!')
        return super().form_valid(form)


@require_POST
def log_out(request):
    """Log out. This only runs from the button, never from a link."""
    logout(request)
    messages.success(request, '登出咗 You are logged out.')
    return redirect('login')


@login_required
def night_new(request):
    """Start a game night. Whoever starts it is the host."""
    form = NightForm(request.POST or None)
    form.instance.host = request.user
    rules_for(request.user).copy_to(form.instance)
    if form.is_valid():
        night = form.save()
        messages.success(request, f'開枱 {night.title} is ready.')
        return redirect('night_table', pk=night.pk)
    return render(request, 'scorebook/night_form.html', {'form': form})


@login_required
def night_table(request, pk):
    """Show who is sitting where."""
    night = nights_for(request.user).filter(pk=pk).first()
    if night is None:
        return refuse(request, 'You are not in that game night.')
    # Newest first, with what the host needs to correct a mistake.
    hands = night.hands.select_related('winner', 'discarder').reverse()
    return render(
        request,
        'scorebook/night_table.html',
        {'night': night, 'hands': hands},
    )


@login_required
def night_edit(request, pk):
    """Change a night's name, date or players. Host only."""
    night = GameNight.objects.filter(pk=pk, host=request.user).first()
    if night is None:
        return refuse(request, 'Only the host can change that game night.')
    form = NightForm(request.POST or None, instance=night)
    if form.is_valid():
        form.save()
        messages.success(request, f'改好咗 {night.title} is updated.')
        return redirect('night_table', pk=night.pk)
    return render(request, 'scorebook/night_form.html', {'form': form})


@login_required
def night_delete(request, pk):
    """Ask first, then delete a night and everything in it. Host only."""
    night = GameNight.objects.filter(pk=pk, host=request.user).first()
    if night is None:
        return refuse(request, 'Only the host can delete that game night.')
    if request.method == 'POST':
        night.delete()
        messages.success(request, f'刪除咗 {night.title} is deleted.')
        return redirect('home')
    return render(request, 'scorebook/night_delete.html', {'night': night})


@login_required
def night_money(request, pk):
    """The money log. Players can look, but only the host can save."""
    night = nights_for(request.user).filter(pk=pk).first()
    if night is None:
        return refuse(request, 'You are not in that game night.')
    is_host = night.host == request.user
    if request.method == 'POST' and not is_host:
        return refuse(request, 'Only the host can change the money.')
    forms = None
    if is_host:
        forms = MoneyFormSet(
            request.POST or None, queryset=night.players.all()
        )
        if forms.is_valid():
            forms.save()
            messages.success(request, '記低咗 Money saved.')
            return redirect('night_money', pk=night.pk)
    # Read the night again, so the results show what is really saved.
    night = GameNight.objects.get(pk=pk)
    return render(
        request, 'scorebook/night_money.html', {'night': night, 'forms': forms}
    )


@login_required
def house_rules(request):
    """Set your own prices. They apply to nights you start from now on."""
    form = HouseRulesForm(
        request.POST or None, instance=rules_for(request.user)
    )
    if form.is_valid():
        form.save()
        messages.success(request, '改好咗 House rules saved.')
        return redirect('house_rules')
    return render(request, 'scorebook/house_rules.html', {'form': form})


def scan_hand(request, steps):
    """Read the tiles in a photo, then ask the host to check them."""
    try:
        codes = read_photo(request.user, request.FILES.get('photo'))
    except ScanError as error:
        messages.error(request, str(error))
        return redirect(request.path + steps.link('photo'))
    messages.success(
        request, f'搵到 {len(codes)} 隻牌 Found {len(codes)} tiles.'
    )
    return redirect(request.path + steps.link('tiles', tiles='-'.join(codes)))


@login_required
def hand_new(request, pk):
    """Record a winning hand, one question at a time. Host only."""
    night = GameNight.objects.filter(pk=pk, host=request.user).first()
    if night is None:
        return refuse(request, 'Only the host can record a hand.')
    hand = Hand(
        night=night,
        dealer=night.players.get(seat=night.dealer_seat),
        round_wind=night.round_wind,
    )
    steps = HandSteps(hand, request.POST or request.GET)
    if request.method == 'POST' and steps.step == 'photo':
        return scan_hand(request, steps)
    if request.method == 'POST' and steps.complete:
        # A second tap on Save arrives after the first hand is in.
        if request.POST.get('count') == str(night.hands.count()):
            steps.fill_in()
            hand.save()
            night.move_on_from(hand)
            night.save()
            messages.success(request, '記低咗 Hand saved.')
        return redirect('night_table', pk=night.pk)
    return render(
        request,
        'scorebook/hand_step.html',
        {
            'night': night,
            'steps': steps,
            'count': night.hands.count(),
            'can_scan': is_ready(),
        },
    )


@login_required
def hand_edit(request, pk):
    """Correct a saved hand. It opens with the saved answers. Host only."""
    hand = Hand.objects.filter(pk=pk, night__host=request.user).first()
    if hand is None:
        return refuse(request, 'Only the host can change that hand.')
    night = hand.night
    steps = HandSteps(
        hand, request.POST or request.GET or HandSteps.saved_answers(hand)
    )
    if request.method == 'POST' and steps.step == 'photo':
        return scan_hand(request, steps)
    if request.method == 'POST' and steps.complete:
        steps.fill_in()
        hand.save()
        # Correcting the newest hand can change who deals next.
        if hand == night.hands.last():
            night.move_on_from(hand)
            night.save()
        messages.success(request, '改好咗 Hand updated.')
        return redirect('night_table', pk=night.pk)
    return render(
        request,
        'scorebook/hand_step.html',
        {'night': night, 'steps': steps, 'can_scan': is_ready()},
    )


@login_required
def hand_delete(request, pk):
    """Ask first, then delete a hand. Host only."""
    hand = Hand.objects.filter(pk=pk, night__host=request.user).first()
    if hand is None:
        return refuse(request, 'Only the host can delete that hand.')
    night = hand.night
    if request.method == 'POST':
        if hand == night.hands.last():
            night.go_back_to(hand)
            night.save()
        hand.delete()
        messages.success(request, '刪除咗 Hand deleted.')
        return redirect('night_table', pk=night.pk)
    return render(
        request, 'scorebook/hand_delete.html', {'night': night, 'hand': hand}
    )
