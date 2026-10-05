from apps.persistence.models import VerificationToken


class DjangoVerificationTokenRepository:
    """VerificationToken repository backed by the Django ORM."""

    def create(self, *, certificate, token: str) -> VerificationToken:
        return VerificationToken.objects.create(certificate=certificate, token=token)
