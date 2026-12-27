from django.apps import AppConfig


class WorkConfig(AppConfig):
    name = "apps.work"

    def ready(self):
        from . import signals  # noqa: F401
