"""What shows up in Django's admin panel."""

from django.contrib import admin
from django.templatetags.static import static
from django.utils.html import format_html

from .models import GameNight, Hand, HouseRules, PhotoScan, Player, Tile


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


@admin.register(Tile)
class TileAdmin(admin.ModelAdmin):
    """The 42 tiles, each with its photo."""

    list_display = ['picture', 'name_zh', 'name_en', 'suit', 'number', 'code']
    list_display_links = ['picture', 'name_zh', 'name_en']
    list_filter = ['suit']
    list_per_page = 42
    readonly_fields = ['picture']

    @admin.display(description='photo')
    def picture(self, tile):
        """The photo itself, or nothing before one is chosen."""
        if not tile.photo:
            return '-'
        return format_html(
            '<img src="{}" alt="" width="48" height="64">',
            static(tile.photo_path),
        )


admin.site.register(HouseRules)
admin.site.register(PhotoScan)
