"""A template tag that shows a tile's photo."""

from django import template

from ..models import Tile

register = template.Library()


@register.inclusion_tag('scorebook/tile.html')
def tile(code):
    """Look up a tile by its code, such as 'east', and show its photo."""
    return {'tile': Tile.objects.filter(code=code).first()}
