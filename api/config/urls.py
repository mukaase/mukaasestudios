from django.conf import settings
from django.urls import include, path, re_path
from django.views.static import serve
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.documents import urls as wagtaildocs_urls

from apps.core.views import HealthView, LiveView, SiteSettingsView
from apps.inquiries.views import InquiryCreateView
from apps.services.views import ServiceListView
from apps.work.views import ProjectDetailView, ProjectListView

api_v1_urls = [
    path("site/", SiteSettingsView.as_view(), name="site"),
    path("services/", ServiceListView.as_view(), name="services"),
    path("projects/", ProjectListView.as_view(), name="projects"),
    path("projects/<str:slug>/", ProjectDetailView.as_view(), name="project"),
    path("inquiries/", InquiryCreateView.as_view(), name="inquiries"),
]

urlpatterns = [
    path("admin/", include(wagtailadmin_urls)),
    path("documents/", include(wagtaildocs_urls)),
    path("api/health/", HealthView.as_view(), name="health"),
    path("api/live/", LiveView.as_view(), name="live"),
    path("api/v1/", include((api_v1_urls, "api-v1"))),
]

# On a developer's machine only. In production the bucket serves uploaded files.
if settings.SERVE_MEDIA:
    urlpatterns += [
        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})
    ]
