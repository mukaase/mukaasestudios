import factory
from factory.django import DjangoModelFactory
from wagtail.models import Site

from apps.core.tests.factories import ImageFactory
from apps.services.tests.factories import ServiceFactory
from apps.work.models import ProjectPage, WorkIndexPage


def get_work_page():
    work_page = WorkIndexPage.objects.first()
    if work_page is None:
        home = Site.objects.get(is_default_site=True).root_page
        work_page = home.add_child(instance=WorkIndexPage(title="Work"))
    return work_page


class ProjectFactory(DjangoModelFactory):
    """A published project under the Work page. Pass services=[...] to set them."""

    class Meta:
        model = ProjectPage

    title = factory.Sequence(lambda n: f"Project {n}")
    slug = factory.Sequence(lambda n: f"project-{n}")
    client_name = "Client"
    year = 2026
    summary = "About the work."
    cover_image = factory.SubFactory(ImageFactory)

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        services = kwargs.pop("services", None)
        project = model_class(*args, **kwargs)
        project.services = [ServiceFactory()] if services is None else services
        return get_work_page().add_child(instance=project)
