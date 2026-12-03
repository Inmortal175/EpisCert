---
title: "Administrador (actor)"
type: actor
tags: [actor, administrador, rol, admin]
source: ["docs/spec/02-use-cases.md", "docs/spec/03-requirements.md", "README.md"]
---

# Administrador (actor)

El **único rol** del sistema (single-tenant, WON'T-02: no hay roles múltiples). Usa el
panel `/admin` después de iniciar sesión con usuario y contraseña (RF-19).

## Qué hace

- Define tipos de certificado y sus campos (US-09, RF-01, RF-02).
- Diseña, publica y activa plantillas (US-02, US-03, RF-06 a RF-08).
- Crea promociones, carga participantes y las marca como listas (US-01, RF-03 a RF-05).
- Emite certificados por lote y reintenta los fallidos (US-04, RF-09, RF-16).
- Envía certificados por email (US-10, RF-22).
- Revoca certificados (US-07, RF-13) y consulta la auditoría (US-08, RF-14, RF-17).
- Configura el correo y el branding (RF-22, RF-24 citado en ADR-024).

## Cómo entra

`/login` → `POST /auth/login` → cookies `httpOnly`. Ver [[conceptos/autenticacion-jwt]].

## Relacionado
- [[sintesis/mapa-frontend]] · [[sintesis/flujos-end-to-end]] · [[entidades/verificador-publico]]
