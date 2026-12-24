"""Forms for the scorebook."""

from django.contrib.auth.forms import AuthenticationForm, UserCreationForm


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
