"""What shows up in Django's admin panel."""

from django.contrib import admin

from .models import GameNight, Hand, HouseRules, Player


class PlayerInline(admin.TabularInline):
    """Add the four players on the same page as their game night."""

    model = Player
    extra = 4
    max_num = 4


@admin.register(GameNight)
class GameNightAdmin(admin.ModelAdmin):
    """Game nights, with their players underneath."""

    list_display = ['title', 'date', 'host']
    inlines = [PlayerInline]


@admin.register(Hand)
class HandAdmin(admin.ModelAdmin):
    """Winning hands."""

    list_display = ['winner', 'night', 'fan', 'false_win']


admin.site.register(HouseRules)
