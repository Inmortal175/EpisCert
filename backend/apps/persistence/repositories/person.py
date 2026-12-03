from apps.persistence.models import Person


class DjangoPersonRepository:
    """Person repository backed by the Django ORM."""

    def upsert_by_dni(
        self, *, dni: str, full_name: str, email: str | None = None
    ) -> tuple[Person, str | None]:
        """Devuelve (persona, correo_anterior). El correo anterior solo tiene valor si cambió.

        Un correo vacío nunca borra el existente. Un correo distinto y no vacío actualiza
        la persona: el dato explícito más reciente gana (RF-03).
        """
        person, created = Person.objects.get_or_create(
            dni=dni,
            defaults={"full_name": full_name, "email": email or ""},
        )
        if created or not email or person.email == email:
            return person, None
        previous = person.email
        person.email = email
        person.save(update_fields=["email", "updated_at"])
        return person, previous

    def find_by_dni(self, dni: str) -> Person | None:
        return Person.objects.filter(dni=dni).first()

    def get(self, person_id):
        return Person.objects.filter(id=person_id).first()

    def exists_with_dni(self, dni: str, exclude_id=None) -> bool:
        queryset = Person.objects.filter(dni=dni)
        if exclude_id is not None:
            queryset = queryset.exclude(id=exclude_id)
        return queryset.exists()

    def update(self, person, *, full_name=None, dni=None, email=None) -> Person:
        if full_name is not None:
            person.full_name = full_name
        if dni is not None:
            person.dni = dni
        if email is not None:
            person.email = email
        person.save()
        return person
