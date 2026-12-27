from django.db.models import Prefetch
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.pagination import PageNumberPagination

from apps.core.models import StudioImage
from apps.core.serializers import IMAGE_SPECS

from .models import ProjectPage
from .serializers import (
    ProjectDetailSerializer,
    ProjectFilterSerializer,
    ProjectListSerializer,
)


def published_projects():
    """Projects anyone may see, in the order set in the admin."""
    images = StudioImage.objects.prefetch_renditions(*IMAGE_SPECS)
    return (
        ProjectPage.objects.live()
        .public()
        .order_by("path")
        .prefetch_related("services", Prefetch("cover_image", queryset=images))
    )


class ProjectPagination(PageNumberPagination):
    page_size = 12
    page_size_query_param = "page_size"
    max_page_size = 50


class ProjectListView(ListAPIView):
    """Published projects. Filters: ?service=<slug> and ?featured=true."""

    serializer_class = ProjectListSerializer
    pagination_class = ProjectPagination

    def get_queryset(self):
        # A plain dict, because DRF reads a missing boolean in a QueryDict as False.
        filters = ProjectFilterSerializer(data=self.request.query_params.dict())
        filters.is_valid(raise_exception=True)

        projects = published_projects()
        if service := filters.validated_data.get("service"):
            projects = projects.filter(services__slug=service, services__is_active=True)
        if "featured" in filters.validated_data:
            projects = projects.filter(featured=filters.validated_data["featured"])
        return projects


class ProjectDetailView(RetrieveAPIView):
    """One published project with its full body."""

    serializer_class = ProjectDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return published_projects()
