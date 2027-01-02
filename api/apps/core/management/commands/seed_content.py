from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image
from wagtail.models import Site

from apps.core.models import SiteSettings, StudioImage
from apps.services.models import Service
from apps.work.models import ProjectPage, WorkIndexPage

SERVICES = [
    {
        "name": "Graphic design",
        "slug": "graphic-design",
        "short_description": (
            "Posters, social posts and print that get your message across at a glance."
        ),
        "deliverables": [
            "Social media graphics",
            "Posters and flyers",
            "Print and merchandise",
        ],
    },
    {
        "name": "Brand identity",
        "slug": "brand-identity",
        "short_description": (
            "A logo, colours, type and clear rules, so your business looks like "
            "itself everywhere."
        ),
        "deliverables": [
            "Logo and variations",
            "Colours and typography",
            "Brand guidelines",
        ],
    },
    {
        "name": "Motion graphics",
        "slug": "motion-graphics",
        "short_description": (
            "Your logo, flyers and messages in motion, made for social media and "
            "screens."
        ),
        "deliverables": [
            "Animated logos",
            "Animated flyers",
            "Short social media videos",
        ],
    },
    {
        "name": "Web development",
        "slug": "web-development",
        "short_description": (
            "Fast, accessible websites that work well on any phone and are easy "
            "to update."
        ),
        "deliverables": [
            "Mobile-first website",
            "Admin area to edit your content",
            "Search engine basics",
        ],
    },
]

SAMPLE_PROJECTS = [
    {
        "title": "[Sample] Brand identity project",
        "slug": "sample-brand-identity",
        "services": ["graphic-design", "brand-identity"],
        "cover_colour": "#FF4200",
        "cover_description": "Plain orange placeholder image",
        "featured": True,
        "live_url": "",
    },
    {
        "title": "[Sample] Website project",
        "slug": "sample-website",
        "services": ["web-development"],
        "cover_colour": "#F3E6D0",
        "cover_description": "Plain cream placeholder image",
        "featured": False,
        "live_url": "https://example.com",
    },
]


class Command(BaseCommand):
    help = "Add starter content where there is none. Never changes existing content."

    def add_arguments(self, parser):
        parser.add_argument(
            "--samples",
            action="store_true",
            help="Also add two published sample projects. Not for the live site.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        self.seed_site_settings()
        self.seed_services()
        work_page = self.seed_work_page()
        if options["samples"]:
            for data in SAMPLE_PROJECTS:
                self.seed_sample_project(work_page, data)

    def seed_site_settings(self):
        site = Site.objects.get(is_default_site=True)
        _, created = SiteSettings.objects.get_or_create(site=site)
        self.report("Site settings", created)

    def seed_services(self):
        # Check for any service, not each slug, so that renaming or deleting a
        # starter service doesn't bring it back the next time this runs.
        if Service.objects.exists():
            self.report("Services", created=False)
            return
        for position, data in enumerate(SERVICES, start=1):
            deliverables = [("item", text) for text in data["deliverables"]]
            Service.objects.create(
                **{**data, "deliverables": deliverables}, sort_order=position
            )
        self.report("Services", created=True)

    def seed_work_page(self):
        work_page = WorkIndexPage.objects.first()
        created = work_page is None
        if created:
            home = Site.objects.get(is_default_site=True).root_page
            work_page = home.add_child(instance=WorkIndexPage(title="Work"))
        self.report("Work page", created)
        return work_page

    def seed_sample_project(self, work_page, data):
        created = not ProjectPage.objects.filter(slug=data["slug"]).exists()
        if created:
            project = ProjectPage(
                title=data["title"],
                slug=data["slug"],
                client_name="Sample client",
                year=2026,
                summary="Sample text, to be replaced by one or two lines on the work.",
                cover_image=self.create_cover(data),
                live_url=data["live_url"],
                featured=data["featured"],
                body=[
                    ("heading", "The problem"),
                    ("rich_text", "<p>Sample text: what the client needed.</p>"),
                    ("heading", "The process"),
                    ("rich_text", "<p>Sample text: how the work took shape.</p>"),
                    ("heading", "The result"),
                    ("stat", {"label": "Sample result", "value": "100%"}),
                    ("quote", {"text": "Sample quote.", "attribution": "Client"}),
                ],
                live=False,
            )
            project.services = Service.objects.filter(slug__in=data["services"])
            work_page.add_child(instance=project)
            project.save_revision().publish()
        self.report(data["title"], created)

    def create_cover(self, data):
        buffer = BytesIO()
        Image.new("RGB", (1600, 1200), data["cover_colour"]).save(buffer, "PNG")
        return StudioImage.objects.create(
            title=f"{data['title']} cover",
            description=data["cover_description"],
            file=ContentFile(buffer.getvalue(), name=f"{data['slug']}.png"),
        )

    def report(self, label, created):
        self.stdout.write(f"{label}: {'added' if created else 'already there'}")
