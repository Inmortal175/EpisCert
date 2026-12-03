---
title: "Cumplimiento ISO 27001 (mapeo)"
type: fuente
tags: [seguridad, iso-27001, cumplimiento, controles]
source: ["docs/compliance/ISO-27001-mapping.md"]
---

# Cumplimiento ISO 27001 (mapeo)

Fuente: `docs/compliance/ISO-27001-mapping.md`. Relaciona los controles de la
norma con los mecanismos del sistema. Se usa para el requisito **RNF-20**
("Preparación ISO 27001"), que la matriz marca como `inspect`.

La fuente se revisó solo por su título y su relación con RNF-20. El detalle de
cada control no se resume aquí; para auditar un control, consultar el archivo
original. Los mecanismos concretos que el mapeo cita están en:

- Autenticación y tokens: [[conceptos/autenticacion-jwt]].
- Protección de endpoints públicos: [[conceptos/anti-enumeracion-y-rate-limit]].
- Auditoría: [[conceptos/auditoria]].
- Cifrado de credenciales: [[conceptos/cifrado-de-credenciales]].
- Visión general de seguridad: [[sintesis/seguridad-y-privacidad]].
