from rest_framework.generics import ListAPIView

from .models import Service
from .serializers import ServiceSerializer


class ServiceListView(ListAPIView):
    """Active services in the order set in the admin."""

    queryset = Service.objects.filter(is_active=True)
    serializer_class = ServiceSerializer
    pagination_class = None
