"""Person views (RF-03): the admin can correct a holder's data."""
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.response import Response

from apps.api.serializers.person import PersonReadSerializer, PersonWriteSerializer
from apps.application.enrollment.participant_service import ParticipantService
from apps.persistence.models import Person


class PersonViewSet(viewsets.GenericViewSet):
    http_method_names = ["get", "patch", "head", "options"]
    queryset = Person.objects.all()

    def get_serializer_class(self):
        return (
            PersonReadSerializer
            if self.action == "retrieve"
            else PersonWriteSerializer
        )

    def retrieve(self, request, *args, **kwargs):
        person = self.get_object()
        return Response(PersonReadSerializer(person).data)

    @extend_schema(
        request=PersonWriteSerializer, responses={200: PersonReadSerializer}
    )
    def partial_update(self, request, *args, **kwargs):
        person = self.get_object()
        serializer = PersonWriteSerializer(person, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        updated = ParticipantService().update_person(
            person.id,
            full_name=data.get("full_name"),
            dni=data.get("dni"),
            email=data.get("email"),
        )
        return Response(PersonReadSerializer(updated).data)
