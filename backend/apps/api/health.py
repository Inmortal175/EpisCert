"""Sonda de vida para la plataforma de contenedores (sin tocar BD ni caché)."""
from django.http import JsonResponse


def health(request):
    return JsonResponse({"status": "ok"})
