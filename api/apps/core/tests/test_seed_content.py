import pytest
from django.core.management import call_command

from apps.core.models import SiteSettings
from apps.services.models import Service
from apps.work.models import ProjectPage, WorkIndexPage

pytestmark = pytest.mark.django_db


def test_adds_settings_and_services():
    call_command("seed_content")

    assert SiteSettings.objects.get().tagline == "Allow, let us cook."
    assert list(Service.objects.values_list("name", "is_active")) == [
        ("Graphic design", True),
        ("Brand identity", True),
        ("Motion graphics", True),
        ("Web development", True),
    ]
    for service in Service.objects.all():
        service.full_clean()
        assert len(service.deliverables) == 3
        assert service.starting_price_ghs is None


def test_running_again_keeps_edits():
    call_command("seed_content")
    SiteSettings.objects.update(tagline="Edited.")
    Service.objects.filter(slug="graphic-design").update(name="Design", slug="design")
    Service.objects.filter(slug="web-development").delete()

    call_command("seed_content")

    assert SiteSettings.objects.get().tagline == "Edited."
    assert list(Service.objects.values_list("name", flat=True)) == [
        "Design",
        "Brand identity",
        "Motion graphics",
    ]


def test_adds_work_page_without_samples():
    call_command("seed_content")

    assert WorkIndexPage.objects.get().title == "Work"
    assert not ProjectPage.objects.exists()


def test_samples_are_marked_and_complete(client):
    call_command("seed_content", samples=True)

    projects = client.get("/api/v1/projects/").json()["results"]

    assert [project["title"] for project in projects] == [
        "[Sample] Brand identity project",
        "[Sample] Website project",
    ]
    for project in projects:
        assert project["services"]
        assert project["cover_image"]["alt"].endswith("placeholder image")
    for project in ProjectPage.objects.all():
        project.full_clean()


def test_running_again_with_samples_adds_nothing():
    call_command("seed_content", samples=True)
    ProjectPage.objects.filter(slug="sample-website").update(title="Edited")

    call_command("seed_content", samples=True)

    assert WorkIndexPage.objects.count() == 1
    assert list(
        ProjectPage.objects.order_by("path").values_list("title", flat=True)
    ) == [
        "[Sample] Brand identity project",
        "Edited",
    ]
