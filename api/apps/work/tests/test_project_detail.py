import pytest
from wagtail.models import PageViewRestriction

from apps.core.tests.factories import ImageFactory
from apps.work.blocks import BodyBlock

from .factories import ProjectFactory, get_work_page

pytestmark = pytest.mark.django_db


def get_project(client, slug="example"):
    response = client.get(f"/api/v1/projects/{slug}/")
    assert response.status_code == 200
    return response.json()


def test_adds_detail_to_the_list_fields(client):
    ProjectFactory(slug="example", live_url="https://example.com")
    [in_list] = client.get("/api/v1/projects/").json()["results"]

    project = get_project(client)

    assert project.items() >= in_list.items()
    assert set(project) - set(in_list) == {"live_url", "seo", "body"}
    assert project["live_url"] == "https://example.com"
    assert project["body"] == []


def test_seo_falls_back_to_title_and_summary(client):
    ProjectFactory(slug="example", title="Title", summary="Summary.")

    assert get_project(client)["seo"] == {"title": "Title", "description": "Summary."}


def test_seo_overrides(client):
    ProjectFactory(slug="example", seo_title="SEO", search_description="For search.")

    assert get_project(client)["seo"] == {"title": "SEO", "description": "For search."}


@pytest.mark.parametrize("slug", ["draft", "private", "unknown"])
def test_not_found(client, slug):
    ProjectFactory(slug="draft", live=False)
    PageViewRestriction.objects.create(
        page=ProjectFactory(slug="private"), restriction_type=PageViewRestriction.LOGIN
    )

    assert client.get(f"/api/v1/projects/{slug}/").status_code == 404


def test_slug_with_akan_letters(client):
    ProjectFactory(slug="ɔdɔ", title="Ɔdɔ")

    assert get_project(client, "ɔdɔ")["title"] == "Ɔdɔ"


def test_every_block_type(client):
    photo = ImageFactory(description="Photo", size=(100, 50))
    body = [
        ("heading", "The problem"),
        ("rich_text", '<p data-block-key="abc12">Some <b>bold</b> text.</p>'),
        ("image", {"image": photo, "caption": "A caption"}),
        ("gallery", [photo, photo]),
        (
            "video_embed",
            {"url": "https://youtu.be/dQw4w9WgXcQ", "title": "Behind the scenes"},
        ),
        ("quote", {"text": "Lovely.", "attribution": "Ama"}),
        ("stat", {"label": "More orders", "value": "40%"}),
    ]
    ProjectFactory(slug="example", body=body)

    result = get_project(client)["body"]

    [source] = result[2]["value"]["sources"]
    photo_json = {"alt": "Photo", "sources": [source]}
    assert (source["width"], source["height"]) == (100, 50)
    assert result == [
        {"type": "heading", "value": "The problem"},
        {"type": "rich_text", "value": "<p>Some <b>bold</b> text.</p>"},
        {"type": "image", "value": {**photo_json, "caption": "A caption"}},
        {"type": "gallery", "value": [photo_json, photo_json]},
        {
            "type": "video_embed",
            "value": {
                "provider": "youtube",
                "embed_url": "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
                "title": "Behind the scenes",
            },
        },
        {"type": "quote", "value": {"text": "Lovely.", "attribution": "Ama"}},
        {"type": "stat", "value": {"label": "More orders", "value": "40%"}},
    ]
    assert {block["type"] for block in result} == set(BodyBlock().child_blocks)


def test_deleted_body_images_are_skipped(client):
    kept, deleted = ImageFactory(description="Kept"), ImageFactory()
    ProjectFactory(
        slug="example",
        body=[
            ("image", {"image": deleted, "caption": ""}),
            ("gallery", [deleted, kept]),
            ("gallery", [deleted]),
        ],
    )
    deleted.delete()

    [gallery] = get_project(client)["body"]

    assert [image["alt"] for image in gallery["value"]] == ["Kept"]


def test_links_between_pages_point_at_the_website(client):
    other = ProjectFactory(slug="other")
    draft = ProjectFactory(slug="draft", live=False)

    def link(page):
        return f'<a linktype="page" id="{page.pk}">x</a>'

    html = f"<p>{link(other)}{link(get_work_page())}{link(draft)}</p>"
    ProjectFactory(slug="example", body=[("rich_text", html)])

    [block] = get_project(client)["body"]

    assert block["value"] == (
        '<p><a href="/work/other">x</a><a href="/work">x</a><a>x</a></p>'
    )
