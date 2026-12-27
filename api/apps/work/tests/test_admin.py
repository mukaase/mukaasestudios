import pytest
from django.urls import reverse
from wagtail.test.utils.form_data import nested_form_data, streamfield

from apps.core.tests.factories import ImageFactory
from apps.services.tests.factories import ServiceFactory
from apps.work.models import ProjectPage, WorkIndexPage

from .factories import ProjectFactory, get_work_page

pytestmark = pytest.mark.django_db


def add_project(admin_client, **data):
    url = reverse(
        "wagtailadmin_pages:add", args=("work", "projectpage", get_work_page().pk)
    )
    fields = {"title": "New", "slug": "new", "body": streamfield([]), **data}
    return admin_client.post(url, nested_form_data(fields))


def complete_fields():
    return {
        "client_name": "Client",
        "year": "2026",
        "services": ServiceFactory().pk,
        "summary": "About the work.",
        "cover_image": ImageFactory().pk,
    }


def test_project_list_shows_drag_handles(admin_client):
    ProjectFactory(title="Listed project")

    response = admin_client.get(
        reverse("wagtailadmin_explore", args=(get_work_page().pk,))
    )

    content = response.content.decode()
    assert response.status_code == 200
    assert "Listed project" in content
    assert "w-orderable" in content


def test_publish_a_project(admin_client):
    response = add_project(
        admin_client, **complete_fields(), **{"action-publish": "Publish"}
    )

    assert response.status_code == 302
    project = ProjectPage.objects.get()
    assert project.live
    assert project.services.count() == 1


def test_unfinished_project_can_only_be_a_draft(admin_client):
    response = add_project(admin_client, **{"action-publish": "Publish"})
    assert response.status_code == 200
    assert set(response.context["form"].errors) == {
        "client_name",
        "year",
        "services",
        "summary",
        "cover_image",
    }

    response = add_project(admin_client)
    assert response.status_code == 302
    assert not ProjectPage.objects.get().live


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("year", "26"),
        ("summary", "x" * 201),
        ("live_url", "not a link"),
        (
            "body",
            streamfield([("video_embed", {"url": "https://x.com/1", "title": "x"})]),
        ),
        (
            "body",
            streamfield(
                [("video_embed", {"url": "https://vimeo.com/76979871", "title": ""})]
            ),
        ),
    ],
)
def test_invalid_values_are_rejected(admin_client, field, value):
    data = {**complete_fields(), field: value}

    response = add_project(admin_client, **data, **{"action-publish": "Publish"})

    assert response.status_code == 200
    assert set(response.context["form"].errors) == {field}


def test_page_structure():
    work_page = get_work_page()

    assert ProjectPage.can_create_at(work_page)
    assert not ProjectPage.can_create_at(work_page.get_parent())
    assert not WorkIndexPage.can_create_at(work_page.get_parent())


def test_cover_image_in_use_cannot_be_deleted(admin_client):
    image = ProjectFactory().cover_image

    admin_client.post(reverse("wagtailimages:delete", args=(image.pk,)))

    image.refresh_from_db()  # still there
