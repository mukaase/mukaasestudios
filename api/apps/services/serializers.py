from rest_framework import serializers

from apps.core.serializers import RichTextHTMLField

from .models import Service


class ServiceSerializer(serializers.ModelSerializer):
    description = RichTextHTMLField()
    deliverables = serializers.SerializerMethodField()

    class Meta:
        model = Service
        fields = [
            "name",
            "slug",
            "short_description",
            "description",
            "deliverables",
            "starting_price_ghs",
        ]

    def get_deliverables(self, service) -> list[str]:
        return [item.value for item in service.deliverables]
