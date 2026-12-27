import logging

from django.db import Error, connection
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import SiteSettings
from .serializers import SiteSettingsSerializer

logger = logging.getLogger(__name__)


class HealthView(APIView):
    """Report whether the API is up and can reach its database."""

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Error:
            logger.exception("Health check could not reach the database")
            return Response(
                {"status": "error", "database": "unreachable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"status": "ok", "database": "ok"})


class LiveView(APIView):
    """Report that the API is running, without waking the database."""

    def get(self, request):
        return Response({"status": "ok"})


class SiteSettingsView(APIView):
    """Tagline, contact details and social links."""

    def get(self, request):
        site_settings = SiteSettings.for_request(request)
        return Response(SiteSettingsSerializer(site_settings).data)
