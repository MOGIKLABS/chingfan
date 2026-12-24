"""What each page does."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import LogInForm, RegisterForm


@login_required
def home(request):
    """The first page people see once they are logged in."""
    return render(request, 'scorebook/home.html')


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
