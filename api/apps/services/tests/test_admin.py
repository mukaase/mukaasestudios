from django.urls import reverse
from wagtail.test.utils.form_data import nested_form_data, rich_text, streamfield

from apps.services.models import Service

from .factories import ServiceFactory


def test_list_shows_services_in_order(admin_client):
    ServiceFactory(name="Second", sort_order=2)
    ServiceFactory(name="First", sort_order=1)

    response = admin_client.get(reverse(Service.snippet_viewset.get_url_name("list")))

    content = response.content.decode()
    assert response.status_code == 200
    assert content.index("First") < content.index("Second")
    assert "w-orderable" in content  # drag handles are on by default


def test_new_service_goes_last(admin_client):
    ServiceFactory(sort_order=1)
    ServiceFactory(sort_order=2)

    response = admin_client.post(
        reverse(Service.snippet_viewset.get_url_name("add")),
        nested_form_data(
            {
                "name": "Motion",
                "slug": "motion",
                "short_description": "Things that move.",
                "description": rich_text("<p>Short clips.</p>"),
                "deliverables": streamfield([("item", "One clip")]),
                "starting_price_ghs": "",
                "is_active": "on",
            }
        ),
    )

    assert response.status_code == 302
    service = Service.objects.last()
    assert (service.name, service.sort_order) == ("Motion", 3)
    assert [item.value for item in service.deliverables] == ["One clip"]
