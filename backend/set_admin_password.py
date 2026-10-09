#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.dev')
django.setup()

from django.contrib.auth.models import User

try:
    user = User.objects.get(username='admin')
    user.set_password('admin123')
    user.save()
    print(f"✓ Contraseña establecida para usuario 'admin'")
    print(f"✓ Usuario: admin")
    print(f"✓ Contraseña: admin123")
except User.DoesNotExist:
    print("✗ Usuario admin no encontrado")
except Exception as e:
    print(f"✗ Error: {e}")
