from wagtail.admin.ui.tables import BooleanColumn
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from .models import Service


class ServiceViewSet(SnippetViewSet):
    model = Service
    icon = "list-ul"
    add_to_admin_menu = True
    menu_order = 150  # right after Pages
    ordering = "sort_order"  # shows the drag handles by default
    list_display = [
        "name",
        "starting_price_ghs",
        BooleanColumn("is_active", label="Active", sort_key="is_active"),
    ]


register_snippet(ServiceViewSet)
