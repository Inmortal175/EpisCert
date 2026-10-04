# Mapeo de controles ISO/IEC 27001:2022

**Alcance**: Controles del Anexo A aplicables al Sistema de Generación de Certificados.

**Convención**: cada control se mapea a uno o más RNF/RF, y a su test correspondiente.

---

## A.5 — Controles organizacionales

### A.5.7 — Inteligencia de amenazas
| Requisito | Descripción |
|---|---|
| RNF-22 | Detección de reuso de refresh tokens |
| RNF-26 | Alertas de anomalías en endpoints públicos |
| **Test** | `test_refresh_reuse_invalidates_chain`, `test_anomaly_alert_triggered` |

### A.5.15 — Control de acceso
| Requisito | Descripción |
|---|---|
| RNF-07 | Auth obligatoria en endpoints admin |
| RF-19 | Autenticación con JWT |
| **Test** | `test_admin_endpoints_require_auth` |

### A.5.16 — Gestión de identidad
| Requisito | Descripción |
|---|---|
| RF-19 | Identidad única por usuario admin |
| **Test** | `test_single_admin_user` |

### A.5.17 — Información de autenticación
| Requisito | Descripción |
|---|---|
| RNF-21 | Rotación de refresh |
| RNF-28 | Gestión de secretos |
| RNF-29 | Rotación de claves JWT |
| **Test** | `test_refresh_rotation_on_use`, `test_secrets_not_in_repo`, `test_jwt_key_rotation` |

### A.5.33 — Protección de registros
| Requisito | Descripción |
|---|---|
| RNF-37 | Retención de datos (auditoría ≥ 5 años) |
| **Test** | `test_audit_log_retention` |

---

## A.8 — Controles tecnológicos

### A.8.5 — Autenticación segura
| Requisito | Descripción |
|---|---|
| RNF-23 | Tokens en cookies httpOnly |
| RNF-30 | Bloqueo por intentos fallidos |
| RF-19 | Política JWT |
| **Test** | `test_tokens_in_httponly_cookie`, `test_account_lockout_after_failed_attempts` |

### A.8.10 — Eliminación de información
| Requisito | Descripción |
|---|---|
| RNF-37 | Excel de origen eliminado tras 30 días |
| **Test** | `test_excel_files_deleted_after_retention` |

### A.8.11 — Enmascaramiento de datos
| Requisito | Descripción |
|---|---|
| RNF-24 | Respuesta uniforme (anti-enumeración) |
| RF-21 | Anti-enumeración |
| **Test** | `test_verify_response_uniform` |

### A.8.12 — Prevención de fuga de datos
| Requisito | Descripción |
|---|---|
| RNF-06 | Privacidad en endpoints públicos |
| RNF-24 | Respuesta uniforme |
| RF-21 | Anti-enumeración |
| **Test** | `test_verify_response_whitelist_fields` |

### A.8.15 — Logging
| Requisito | Descripción |
|---|---|
| RNF-09 | Auditoría de acciones |
| RNF-25 | Auditoría de accesos públicos |
| **Test** | `test_audit_log_records_*` |

### A.8.16 — Monitoreo
| Requisito | Descripción |
|---|---|
| RNF-25 | Auditoría de accesos públicos |
| RNF-26 | Alertas de anomalías |
| **Test** | `test_anomaly_alert_*` |

### A.8.20 — Seguridad de redes
| Requisito | Descripción |
|---|---|
| RNF-08 | Rate limiting |
| RNF-27 | TLS obligatorio |
| RNF-35 | Headers de seguridad |
| **Test** | `test_rate_limit_*`, `test_tls_enforced`, `test_security_headers` |

### A.8.24 — Uso de criptografía
| Requisito | Descripción |
|---|---|
| RNF-05 | Entropía de tokens |
| RNF-23 | Cookies Secure |
| RNF-27 | TLS 1.2+ |
| RNF-28 | Gestión de secretos |
| RNF-29 | Rotación de claves |
| RNF-36 | Cifrado de PDFs en reposo |
| **Test** | `test_token_has_minimum_entropy`, `test_secure_cookies`, `test_tls_enforced`, `test_pdf_encrypted_at_rest` |

### A.8.28 — Desarrollo seguro
| Requisito | Descripción |
|---|---|
| RNF-31 | Validación de PDFs |
| RNF-32 | Validación de imágenes |
| RNF-33 | Sanitización de Excel |
| RNF-34 | Prevención de path traversal |
| **Test** | `test_pdf_magic_bytes`, `test_image_magic_bytes`, `test_excel_no_formula_execution`, `test_path_traversal_prevented` |

---

## Resumen de cobertura

| Control | Requisitos | Tests |
|---|---|---|
| A.5.7 | RNF-22, RNF-26 | 2 |
| A.5.15 | RNF-07, RF-19 | 1 |
| A.5.16 | RF-19 | 1 |
| A.5.17 | RNF-21, RNF-28, RNF-29 | 3 |
| A.5.33 | RNF-37 | 1 |
| A.8.5 | RNF-23, RNF-30, RF-19 | 2 |
| A.8.10 | RNF-37 | 1 |
| A.8.11 | RNF-24, RF-21 | 1 |
| A.8.12 | RNF-06, RNF-24, RF-21 | 1 |
| A.8.15 | RNF-09, RNF-25 | 2 |
| A.8.16 | RNF-25, RNF-26 | 2 |
| A.8.20 | RNF-08, RNF-27, RNF-35 | 3 |
| A.8.24 | RNF-05, RNF-23, RNF-27, RNF-28, RNF-29, RNF-36 | 4 |
| A.8.28 | RNF-31..RNF-34 | 4 |

**Total**: 14 controles del Anexo A cubiertos, 28 tests asociados.