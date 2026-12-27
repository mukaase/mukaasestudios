import pytest
from wagtail.models import PageViewRestriction

from apps.core.tests.factories import ImageFactory
from apps.services.tests.factories import ServiceFactory

from .factories import ProjectFactory, get_work_page

pytestmark = pytest.mark.django_db

URL = "/api/v1/projects/"


def get_slugs(client, **params):
    response = client.get(URL, params)
    assert response.status_code == 200
    return [project["slug"] for project in response.json()["results"]]


def test_response_shape(client):
    ProjectFactory(
        title="Example",
        slug="example",
        client_name="Example client",
        year=2025,
        summary="One line.",
        services=[ServiceFactory(name="Brand identity", slug="brand-identity")],
        featured=True,
        cover_image=ImageFactory(description="Orange mug", size=(2000, 1000)),
    )

    data = client.get(URL).json()

    sources = data["results"][0]["cover_image"].pop("sources")
    assert [(s["width"], s["height"]) for s in sources] == [(800, 400), (1600, 800)]
    assert data == {
        "count": 1,
        "next": None,
        "previous": None,
        "results": [
            {
                "title": "Example",
                "slug": "example",
                "client_name": "Example client",
                "year": 2025,
                "summary": "One line.",
                "services": [{"name": "Brand identity", "slug": "brand-identity"}],
                "featured": True,
                "cover_image": {"alt": "Orange mug"},
            }
        ],
    }


def test_no_projects(client):
    assert client.get(URL).json()["results"] == []


def test_order_follows_the_admin(client):
    first = ProjectFactory(slug="first")
    ProjectFactory(slug="second")
    third = ProjectFactory(slug="third")
    assert get_slugs(client) == ["first", "second", "third"]

    third.move(first, pos="left")

    assert get_slugs(client) == ["third", "first", "second"]


def test_only_public_published_projects(client):
    ProjectFactory(slug="published")
    ProjectFactory(slug="draft", live=False)
    private = ProjectFactory(slug="private")
    PageViewRestriction.objects.create(
        page=private, restriction_type=PageViewRestriction.LOGIN
    )

    assert get_slugs(client) == ["published"]


def test_filter_by_service(client):
    brand, web = ServiceFactory(slug="brand"), ServiceFactory(slug="web")
    ProjectFactory(slug="both", services=[brand, web])
    ProjectFactory(slug="web-only", services=[web])

    assert get_slugs(client, service="brand") == ["both"]
    assert get_slugs(client, service="web") == ["both", "web-only"]
    assert get_slugs(client, service="unknown") == []


def test_hidden_services_are_left_out(client):
    hidden = ServiceFactory(slug="hidden", is_active=False)
    ProjectFactory(slug="project", services=[hidden, ServiceFactory(slug="shown")])

    [project] = client.get(URL).json()["results"]

    assert [service["slug"] for service in project["services"]] == ["shown"]
    assert get_slugs(client, service="hidden") == []


def test_filter_by_featured(client):
    ProjectFactory(slug="featured", featured=True)
    ProjectFactory(slug="other")

    assert get_slugs(client, featured="true") == ["featured"]
    assert get_slugs(client, featured="false") == ["other"]
    assert get_slugs(client) == ["featured", "other"]


def test_filters_combine(client):
    brand = ServiceFactory(slug="brand")
    ProjectFactory(slug="match", services=[brand], featured=True)
    ProjectFactory(slug="not-featured", services=[brand])
    ProjectFactory(slug="other-service", featured=True)

    assert get_slugs(client, service="brand", featured="true") == ["match"]


def test_invalid_featured_value(client):
    response = client.get(URL, {"featured": "maybe"})

    assert response.status_code == 400
    assert list(response.json()) == ["featured"]


def test_paging(client):
    for _ in range(13):
        ProjectFactory()

    first = client.get(URL).json()
    second = client.get(first["next"]).json()

    assert (first["count"], len(first["results"])) == (13, 12)
    assert (len(second["results"]), second["next"]) == (1, None)
    assert len(get_slugs(client, page_size=5)) == 5
    assert client.get(URL, {"page": 3}).status_code == 404


def test_query_count_does_not_grow_with_projects(
    client, django_assert_num_queries, django_assert_max_num_queries
):
    get_work_page()
    ProjectFactory()
    client.get(URL)  # creates the resized images
    with django_assert_max_num_queries(10) as queries:
        client.get(URL)
    expected = len(queries)
    ProjectFactory()
    ProjectFactory()
    client.get(URL)

    with django_assert_num_queries(expected):
        client.get(URL)
