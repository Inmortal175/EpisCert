from apps.persistence.models import Person


class DjangoPersonRepository:
    """Person repository backed by the Django ORM."""

    def upsert_by_dni(
        self, *, dni: str, full_name: str, email: str | None = None
    ) -> Person:
        person, _created = Person.objects.get_or_create(
            dni=dni,
            defaults={"full_name": full_name, "email": email or ""},
        )
        return person

    def find_by_dni(self, dni: str) -> Person | None:
        return Person.objects.filter(dni=dni).first()
