import pytest
from django.urls import reverse
from wagtail.models import Page, PageViewRestriction

from apps.work.models import ProjectPage

from .factories import ProjectFactory, get_work_page

pytestmark = pytest.mark.django_db


def test_publish_and_unpublish(refreshed):
    project = ProjectFactory()
    revision = project.save_revision()

    assert refreshed(revision.publish) == {"projects"}
    assert refreshed(project.unpublish) == {"projects"}


def test_saving_a_draft_changes_nothing(refreshed):
    project = ProjectFactory()
    project.title = "Unfinished idea"

    assert refreshed(project.save_revision) == set()


def test_drag_to_reorder(admin_client, refreshed):
    first, last = ProjectFactory(), ProjectFactory()
    url = reverse("wagtailadmin_pages:set_page_position", args=[last.pk])

    assert refreshed(lambda: admin_client.post(f"{url}?position=0")) == {"projects"}
    assert list(get_work_page().get_children()) == [last.page_ptr, first.page_ptr]


# Bulk actions in the admin can delete through the base Page class.
@pytest.mark.parametrize("model", [ProjectPage, Page])
def test_delete(model, refreshed):
    project = model.objects.get(pk=ProjectFactory().pk)

    assert refreshed(project.delete) == {"projects"}


def test_privacy(refreshed):
    project = ProjectFactory()
    restriction = PageViewRestriction(page=project, restriction_type="login")

    assert refreshed(restriction.save) == {"projects"}
    assert refreshed(restriction.delete) == {"projects"}
