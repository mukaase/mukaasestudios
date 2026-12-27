import factory
from factory.django import DjangoModelFactory

from apps.services.models import Service


class ServiceFactory(DjangoModelFactory):
    class Meta:
        model = Service

    name = factory.Sequence(lambda n: f"Service {n}")
    slug = factory.Sequence(lambda n: f"service-{n}")
    short_description = "What this service is about."
    sort_order = factory.Sequence(lambda n: n)
