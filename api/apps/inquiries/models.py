from urllib.parse import quote

from django.core.validators import MaxLengthValidator, MinLengthValidator
from django.db import models


class Inquiry(models.Model):
    """A "Start a project" brief sent from the website."""

    class BudgetRange(models.TextChoices):
        UNDER_2000 = "under_2000", "Under GHS 2,000"
        FROM_2000_TO_5000 = "2000_5000", "GHS 2,000–5,000"
        FROM_5000_TO_15000 = "5000_15000", "GHS 5,000–15,000"
        OVER_15000 = "over_15000", "GHS 15,000+"
        NOT_SURE = "not_sure", "Not sure"

    class Timeline(models.TextChoices):
        ASAP = "asap", "ASAP"
        WITHIN_A_MONTH = "within_a_month", "Within a month"
        ONE_TO_THREE_MONTHS = "one_to_three_months", "1–3 months"
        FLEXIBLE = "flexible", "Flexible"

    class Source(models.TextChoices):
        INSTAGRAM = "instagram", "Instagram"
        TIKTOK = "tiktok", "TikTok"
        WHATSAPP = "whatsapp", "WhatsApp"
        REFERRAL = "referral", "Referral"
        SEARCH = "search", "Search"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        QUOTED = "quoted", "Quoted"
        WON = "won", "Won"
        LOST = "lost", "Lost"

    # Written by the visitor
    name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    whatsapp = models.CharField("WhatsApp", max_length=15, blank=True)
    company = models.CharField(max_length=120, blank=True)
    service = models.ForeignKey(
        "services.Service",
        # Services with enquiries can be hidden but not deleted, to keep the history.
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="inquiries",
    )
    budget_range = models.CharField(
        "budget",
        max_length=20,
        choices=BudgetRange,
        default=BudgetRange.NOT_SURE,
    )
    timeline = models.CharField(
        max_length=20, choices=Timeline, default=Timeline.FLEXIBLE
    )
    message = models.TextField(
        validators=[MinLengthValidator(20), MaxLengthValidator(3000)]
    )
    source = models.CharField(
        "heard about us through", max_length=20, choices=Source, blank=True
    )

    # Set by the studio
    status = models.CharField(max_length=20, choices=Status, default=Status.NEW)
    internal_notes = models.TextField(
        blank=True, help_text="Only visible here, never to the client."
    )

    # Set automatically
    ip_hash = models.CharField(max_length=64, editable=False)
    user_agent = models.CharField(max_length=300, blank=True, editable=False)
    email_sent = models.BooleanField(default=False, editable=False)
    created_at = models.DateTimeField("received", auto_now_add=True)

    class Meta:
        verbose_name = "enquiry"
        verbose_name_plural = "enquiries"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["ip_hash", "created_at"])]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(email="", whatsapp=""),
                name="inquiry_has_email_or_whatsapp",
            )
        ]

    def __str__(self):
        return self.name

    @property
    def service_name(self):
        return self.service.name if self.service else "Not sure yet"

    @property
    def whatsapp_reply_url(self):
        """Opens a WhatsApp chat with the client, with a greeting ready to send."""
        if not self.whatsapp:
            return ""
        first_name = self.name.split()[0]
        greeting = f"Hi {first_name}, thanks for getting in touch with Mukaase Studios."
        return f"https://wa.me/{self.whatsapp}?text={quote(greeting)}"
