from django.urls import reverse

from apps.services.models import Service

from .factories import ServiceFactory

BOTH = {"services", "projects"}  # projects show the names of their services


def test_add_edit_and_delete(db, refreshed):
    assert refreshed(ServiceFactory) == BOTH

    service = Service.objects.get()
    assert refreshed(service.save) == BOTH
    assert refreshed(service.delete) == BOTH


def test_reorder(admin_client, refreshed):
    first = ServiceFactory(sort_order=1)
    last = ServiceFactory(sort_order=2)
    url = reverse(Service.snippet_viewset.get_url_name("reorder"), args=[last.pk])

    assert refreshed(lambda: admin_client.post(f"{url}?position=0")) == BOTH
    assert list(Service.objects.order_by("sort_order")) == [last, first]
