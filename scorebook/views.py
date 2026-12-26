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
from .models import GameNight, HouseRules, Player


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
    return render(request, 'scorebook/night_table.html', {'night': night})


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
