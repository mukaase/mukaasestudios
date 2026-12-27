from collections.abc import Mapping

from rest_framework import serializers

from apps.services.models import Service

from .models import Inquiry
from .phone import normalise_whatsapp_number


class InquirySerializer(serializers.ModelSerializer):
    service = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Service.objects.filter(is_active=True),
        required=False,
        error_messages={"does_not_exist": "Choose one of the listed services."},
    )
    whatsapp = serializers.CharField(max_length=40, required=False)
    message = serializers.CharField(
        min_length=20,
        max_length=3000,
        error_messages={
            "required": "Tell us about your project.",
            "min_length": "Tell us a little more: at least 20 characters.",
            "max_length": "Please keep this to 3,000 characters or fewer.",
        },
    )

    class Meta:
        model = Inquiry
        fields = [
            "name",
            "email",
            "whatsapp",
            "company",
            "service",
            "budget_range",
            "timeline",
            "message",
            "source",
        ]
        extra_kwargs = {
            "name": {"error_messages": {"required": "Tell us your name."}},
        }

    def to_internal_value(self, data):
        if not isinstance(data, Mapping):
            return super().to_internal_value(data)  # raises the standard error

        # Forms send empty strings for fields left blank: treat them as missing.
        data = {key: value for key, value in data.items() if value not in ("", None)}
        errors = {}
        values = {}
        try:
            values = super().to_internal_value(data)
        except serializers.ValidationError as error:
            errors = error.detail
        # Checked here, not in validate(), so it's reported along with other errors.
        if "email" not in data and "whatsapp" not in data:
            errors["contact"] = [
                "Add an email address or a WhatsApp number so we can reply."
            ]
        if errors:
            raise serializers.ValidationError(errors)
        return values

    def validate_name(self, value):
        # One line only, since it goes in the subject of an email.
        return " ".join(value.split())

    def validate_whatsapp(self, value):
        number = normalise_whatsapp_number(value)
        if number is None:
            raise serializers.ValidationError(
                "Check this number. Outside Ghana, start with the country code."
            )
        return number
