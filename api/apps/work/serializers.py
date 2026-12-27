from rest_framework import serializers

from apps.core.serializers import serialize_image, serialize_rich_text

from .models import ProjectPage
from .video import parse_video_url


def serialize_block(block_type, value, request):
    """The JSON value of one body block, or None if there is nothing to show."""
    match block_type:
        case "heading":
            return value
        case "rich_text":
            return serialize_rich_text(value.source)
        case "image":
            # The image is None if it was deleted from the library.
            if value["image"] is None:
                return None
            return {
                **serialize_image(value["image"], request),
                "caption": value["caption"],
            }
        case "gallery":
            return [serialize_image(image, request) for image in value if image] or None
        case "video_embed":
            video = parse_video_url(value["url"])
            return {**video._asdict(), "title": value["title"]} if video else None
        case "quote":
            return {"text": value["text"], "attribution": value["attribution"]}
        case "stat":
            return {"label": value["label"], "value": value["value"]}
    raise NotImplementedError(f"No JSON form for body block {block_type!r}")


class ProjectListSerializer(serializers.ModelSerializer):
    services = serializers.SerializerMethodField()
    cover_image = serializers.SerializerMethodField()

    class Meta:
        model = ProjectPage
        fields = [
            "title",
            "slug",
            "client_name",
            "year",
            "summary",
            "services",
            "featured",
            "cover_image",
        ]

    def get_services(self, project):
        return [
            {"name": service.name, "slug": service.slug}
            for service in project.services.all()
            if service.is_active
        ]

    def get_cover_image(self, project):
        return serialize_image(project.cover_image, self.context["request"])


class ProjectDetailSerializer(ProjectListSerializer):
    seo = serializers.SerializerMethodField()
    body = serializers.SerializerMethodField()

    class Meta(ProjectListSerializer.Meta):
        fields = [*ProjectListSerializer.Meta.fields, "live_url", "seo", "body"]

    def get_seo(self, project):
        return {
            "title": project.seo_title or project.title,
            "description": project.search_description or project.summary,
        }

    def get_body(self, project):
        request = self.context["request"]
        blocks = (
            (block.block_type, serialize_block(block.block_type, block.value, request))
            for block in project.body
        )
        return [
            {"type": block_type, "value": value}
            for block_type, value in blocks
            if value is not None
        ]


class ProjectFilterSerializer(serializers.Serializer):
    """Validates the query string of the project list."""

    service = serializers.CharField(required=False)
    featured = serializers.BooleanField(required=False)
