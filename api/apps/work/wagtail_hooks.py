from django.utils.html import escape
from wagtail import hooks
from wagtail.rich_text.pages import PageLinkHandler

from .models import ProjectPage, WorkIndexPage


class FrontendPageLinkHandler(PageLinkHandler):
    """Point links between pages at the website, since Django doesn't serve them."""

    @classmethod
    def expand_db_attributes_many(cls, attrs_list):
        paths = [cls.get_path(page) for page in cls.get_many(attrs_list)]
        return [f'<a href="{escape(path)}">' if path else "<a>" for path in paths]

    @staticmethod
    def get_path(page):
        if isinstance(page, ProjectPage) and page.live:
            return f"/work/{page.slug}"
        if isinstance(page, WorkIndexPage):
            return "/work"
        return None


# order=1 runs this after Wagtail's own hook, so that it replaces the default.
@hooks.register("register_rich_text_features", order=1)
def register_page_links(features):
    features.register_link_type(FrontendPageLinkHandler)
