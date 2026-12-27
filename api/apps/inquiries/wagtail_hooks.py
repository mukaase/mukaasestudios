from django.template.defaultfilters import linebreaksbr
from django_filters import DateFromToRangeFilter
from wagtail import hooks
from wagtail.admin.filters import DateRangePickerWidget, WagtailFilterSet
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.admin.ui.tables import BooleanColumn, Column, DateColumn
from wagtail.admin.viewsets.model import ModelViewSet
from wagtail.permission_policies import ModelPermissionPolicy
from wagtail.permissions import register_permission_policy

from .models import Inquiry


class InquiryPermissionPolicy(ModelPermissionPolicy):
    """Enquiries only come from the website, so nobody can add one by hand."""

    def user_has_permission(self, user, action):
        return action != "add" and super().user_has_permission(user, action)


register_permission_policy(Inquiry, InquiryPermissionPolicy(Inquiry))


class InquiryFilterSet(WagtailFilterSet):
    created_at = DateFromToRangeFilter(label="Received", widget=DateRangePickerWidget)

    class Meta:
        model = Inquiry
        fields = ["status", "service", "created_at"]


class ReadOnlyPanel(FieldPanel):
    """What the visitor wrote, with its line breaks, or a note if it's empty."""

    def __init__(self, field_name, empty="Not given", **kwargs):
        super().__init__(field_name, **{**kwargs, "read_only": True})
        self.empty = empty

    def clone_kwargs(self):
        return {**super().clone_kwargs(), "empty": self.empty}

    def format_value_for_display(self, value):
        if value is None or value == "":
            return self.empty
        value = super().format_value_for_display(value)
        # linebreaksbr also escapes any HTML in the text.
        return linebreaksbr(value) if isinstance(value, str) else value


class InquiryViewSet(ModelViewSet):
    model = Inquiry
    name = "inquiries"
    menu_label = "Enquiries"
    icon = "mail"
    add_to_admin_menu = True
    menu_order = 160  # right after Services
    copy_view_enabled = False
    list_display = [
        "name",
        Column("service_name", label="Service", sort_key="service__name"),
        Column("get_budget_range_display", label="Budget"),
        Column("get_status_display", label="Status", sort_key="status"),
        DateColumn("created_at", label="Received", sort_key="created_at"),
        BooleanColumn("email_sent", label="Email sent"),
    ]
    filterset_class = InquiryFilterSet
    search_fields = ["name", "email", "whatsapp", "company", "message"]
    panels = [
        MultiFieldPanel(
            [FieldPanel("status"), FieldPanel("internal_notes")], heading="Follow-up"
        ),
        MultiFieldPanel(
            [
                ReadOnlyPanel("name"),
                ReadOnlyPanel("email"),
                ReadOnlyPanel("whatsapp"),
                ReadOnlyPanel("company"),
            ],
            heading="Client",
        ),
        MultiFieldPanel(
            [
                ReadOnlyPanel("service", empty="Not sure yet"),
                ReadOnlyPanel("budget_range"),
                ReadOnlyPanel("timeline"),
                ReadOnlyPanel("message"),
                ReadOnlyPanel("source"),
            ],
            heading="Project",
        ),
        MultiFieldPanel(
            [ReadOnlyPanel("created_at"), ReadOnlyPanel("email_sent")],
            heading="Received",
        ),
    ]


@hooks.register("register_admin_viewset")
def register_inquiry_viewset():
    return InquiryViewSet()
