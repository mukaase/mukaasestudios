from factory.django import DjangoModelFactory

from apps.inquiries.models import Inquiry


class InquiryFactory(DjangoModelFactory):
    class Meta:
        model = Inquiry

    name = "Ama Mensah"
    email = "ama@example.com"
    message = "We're opening a second shop and need a brand."
