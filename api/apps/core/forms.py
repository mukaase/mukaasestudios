from django import forms
from django.conf import settings
from wagtail.admin.forms.auth import LoginForm
from wagtail.images.forms import BaseImageForm

from .images import is_damaged
from .logins import is_locked_out


class LimitedLoginForm(LoginForm):
    """Wagtail's login form, closed for a while after too many wrong passwords."""

    def clean(self):
        # Before checking the password, so that a right guess doesn't get in either.
        if is_locked_out(self.request):
            raise forms.ValidationError(
                "Too many wrong passwords. Please try again in 15 minutes.",
                code="locked_out",
            )
        return super().clean()


class StudioImageForm(BaseImageForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Images dragged into the admin get their description afterwards, in a form
        # without the file.
        if "file" not in self.fields:
            return
        pixels = settings.WAGTAILIMAGES_MAX_IMAGE_PIXELS
        side = int(pixels**0.5)
        limit = f"{pixels // 10**6} megapixels, such as {side} × {side} pixels"
        self.fields["file"].help_text += f" Maximum size: {limit}."
        self.fields["file"].error_messages["file_too_many_pixels"] = (
            "This image is too large for the server to resize. Export a smaller copy, "
            f"up to {limit}."
        )

    def clean_file(self):
        file = self.cleaned_data["file"]
        if "file" in self.changed_data and is_damaged(file):
            raise forms.ValidationError(
                "This image seems to be damaged. Please export it again.",
                code="damaged",
            )
        return file
