from django.apps import AppConfig


class ScorebookConfig(AppConfig):
    """Tells Django about the scorebook app."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'scorebook'
