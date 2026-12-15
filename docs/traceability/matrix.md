# Matriz de trazabilidad

Documento vivo que mapea cada requisito (`RF`/`RNF`) e invariante (`INV`)
de `docs/spec/` con **evidencia verificable**. Lo consume
`backend/scripts/verify_traceability.py` (`make verify`).

Tipos de evidencia:

- `test`: test backend (`pytest`).
- `e2e`: test end-to-end (Playwright).
- `unit-fe`: test unitario frontend (Vitest).
- `ci`: verificado por CI/config.
- `inspect`: verificado por inspección/diseño (no automatizable en unidad).
- `gap`: pendiente/no implementado (deuda declarada).

| ID | Evidencia | Tipo |
|---|---|---|
| RF-01 | `tests/api/test_certificate_types.py`, `tests/integration/test_code_sequence.py` | test |
| RF-02 | `tests/api/test_certificate_types.py`, `tests/unit/components/admin/certificate-types/FieldsManager.test.tsx` | test |
| RF-03 | `tests/api/test_enrollments.py`, `tests/unit/app/admin/enrollments/new/page.test.tsx`, `tests/unit/components/admin/enrollments/AddParticipantDialog.test.tsx`, `tests/e2e/admin-resources.spec.ts` | test |
| RF-04 | `tests/integration/test_excel_ingestion.py`, `tests/api/test_participants.py`, `tests/api/test_ingestion_errors_csv.py`, `tests/unit/components/admin/enrollments/TemplateDownloadButton.test.tsx`; aviso de cambio de correo (RN-04.12): `tests/integration/test_excel_ingestion.py`, `tests/api/test_ingestion_errors_csv.py`, `frontend/tests/unit/components/admin/enrollments/ExcelUploadForm.test.tsx` | test |
| RF-05 | `tests/api/test_enrollments.py`, `tests/integration/test_excel_ingestion.py` | test |
| RF-06 | `tests/api/test_templates.py`, `tests/integration/test_template_version_service.py`, `tests/api/test_assets.py`, `tests/unit/components/admin/templates/editor/field-palette.test.tsx`, `tests/unit/components/admin/templates/editor/pdf-canvas.test.tsx`, `tests/unit/lib/editor/placement-kinds.test.ts`, `tests/unit/components/admin/templates/editor/ObjectsPanel.test.tsx` (eliminar por objeto y tooltips, T-241/T-242), `tests/unit/components/admin/templates/editor/editor-toolbar.test.tsx` (tooltips), `tests/unit/components/admin/templates/editor/format-panel.test.tsx` (propiedades del QR, T-243), `tests/api/test_templates.py::test_placements_list_exposes_asset_kind_for_image_placements`; detección de cambios (RN-06.14): `frontend/tests/unit/lib/editor/diff.test.ts` | test |
| RF-07 | `tests/unit/test_paragraph_formatter.py`, `tests/unit/test_text_renderer.py`, `tests/unit/test_font_whitelist.py`, `tests/unit/components/admin/templates/editor/placements-layer.test.tsx` | test |
| RF-08 | `tests/integration/test_template_version_service.py`, `tests/integration/test_issuance_active_version.py`, `tests/api/test_templates.py`, `tests/unit/app/admin/templates/[id]/page.test.tsx` | test |
| RF-09 | `tests/integration/test_issuance_service_complete.py`, `tests/integration/test_rendering_service.py`, `tests/integration/test_issuance_batch_transaction.py`, `tests/integration/test_issuance_async.py`, `tests/integration/test_issuance_task.py`, `tests/api/test_issue_async.py` (emisión asíncrona, RN-09.12..RN-09.16), `frontend/tests/unit/components/admin/enrollments/IssuePanel.test.tsx` (RN-09.17), `tests/unit/test_cloudflare_queue.py`, `tests/api/test_issuance_jobs.py`, `frontend/tests/unit/workers/issuance-consumer.test.ts` | test, unit-fe |
| RF-10 | `tests/unit/test_qr_generator.py`, `tests/integration/test_issuance_service_complete.py`, `tests/api/test_assets.py`, `tests/unit/components/admin/templates/editor/AssetPalette.test.tsx` | test |
| RF-11 | `tests/integration/test_public_verification.py`, `tests/unit/test_verification_service.py`, `tests/integration/test_verification_cache.py`, `tests/unit/test_verification_cache_adapter.py` (caché, RN-11.11..RN-11.14), `tests/unit/components/public/HomeSearch.test.tsx`, `tests/unit/lib/csv.test.ts`, `tests/unit/lib/public/certificates.test.ts`; HMAC del throttle y duración mínima: `tests/api/test_public_hardening.py` | test |
| RF-12 | `tests/integration/test_public_verification.py`, `tests/integration/test_public_download.py`, `tests/integration/test_verification_cache.py` (RN-12.7), `tests/unit/components/public/TokenVerification.test.tsx` | test |
| RF-13 | `tests/api/test_certificates.py`, `tests/integration/test_revocation_repository.py` | test |
| RF-14 | `tests/api/test_audit.py`, `tests/integration/test_email_log.py` | test |
| RF-15 | `tests/api/test_certificates.py`, `tests/integration/test_public_download.py`, `tests/api/test_download_etag.py` (ETag/304, RN-15.6), `tests/unit/components/public/HomeSearch.test.tsx`, `tests/unit/components/public/TokenVerification.test.tsx` | test |
| RF-16 | Implementado: `tests/api/test_participants.py` (retry + edición de persona) | test |
| RF-17 | `tests/api/test_audit.py` | test |
| RF-18 | `tests/api/test_templates.py` (incluye `test_preview_draws_simulated_qr_in_qr_placement`, T-243), `tests/integration/test_template_version_service.py`, `tests/integration/test_rendering_service.py` | test |
| RF-19 | `tests/api/test_auth.py`; sesión y revocación: `tests/api/test_auth_session.py`, `frontend/tests/unit/lib/session.test.ts`, `frontend/tests/unit/lib/auth.test.tsx` | test |
| RF-20 | `tests/integration/test_public_rate_limit.py` | test |
| RF-21 | `tests/integration/test_public_privacy.py` | test |
| RF-22 | `tests/integration/test_email_sending.py`, `tests/api/test_email_settings.py`, `tests/api/test_email_logs.py` | test |
| RF-23 | `tests/e2e/home-public.spec.ts`, `tests/unit/components/public/TokenVerification.test.tsx`, `tests/unit/components/public/Footer.test.tsx` (RN-23.7–23.9) | e2e |
| INV-01 | `tests/integration/test_db_enforcement.py`, `tests/integration/test_template_version_service.py` | test |
| INV-02 | OBSOLETA (absorbida por INV-09) | inspect |
| INV-03 | `tests/integration/test_db_enforcement.py`, `tests/unit/test_placement_validator.py` | test |
| INV-04 | `tests/integration/test_excel_ingestion.py`, `tests/integration/test_invariants.py` | test |
| INV-05 | `tests/integration/test_excel_ingestion.py` | test |
| INV-06 | `tests/integration/test_issuance_service_complete.py` | test |
| INV-07 | `tests/unit/test_token_generator.py` | test |
| INV-08 | `tests/unit/test_snapshot_builder.py` | test |
| INV-09 | `tests/integration/test_db_enforcement.py`, `tests/e2e/editor-tools.spec.ts` | test |
| INV-10 | `tests/integration/test_email_log.py` | test |
| INV-11 | `tests/integration/test_code_sequence.py` | test |
| INV-12 | `tests/integration/test_email_settings.py` | test |
| INV-13 | `tests/api/test_theme_settings.py`, `frontend/tests/unit/lib/theme/contrast.test.ts` | test |
| INV-14 | `tests/integration/test_audit_log_immutable.py` | test |
| RNF-01 | `docs/spec/04-performance.md` (presupuesto de emisión); emisión asíncrona por umbral (ADR-026): `tests/integration/test_issuance_async.py`, `tests/integration/test_issuance_task.py`. Carga de 1.000 filas: 58 s con 1 worker (`scripts/bench_issuance.py`, iteración 45) | inspect, test |
| RNF-02 | `docs/spec/04-performance.md` (presupuesto de verificación); caché de verificación y `ETag` (ADR-026): `tests/unit/test_verification_cache_adapter.py`, `tests/integration/test_verification_cache.py`, `tests/api/test_download_etag.py` | inspect, test |
| RNF-03 | `tests/integration/test_render_determinism.py` | test |
| RNF-04 | Operación (healthchecks de Docker Compose) | inspect |
| RNF-05 | `tests/unit/test_token_generator.py` | test |
| RNF-06 | `tests/integration/test_public_privacy.py` | test |
| RNF-07 | `tests/api/test_auth.py`, `tests/api/test_http_methods.py` | test |
| RNF-08 | `tests/integration/test_public_rate_limit.py` | test |
| RNF-09 | `tests/api/test_audit.py` | test |
| RNF-10 | `tests/integration/test_db_enforcement.py` | test |
| RNF-11 | `tests/e2e/template-editor.spec.ts`, `tests/e2e/editor-tools.spec.ts` | e2e |
| RNF-12 | `tests/e2e/home-public.spec.ts` | e2e |
| RNF-13 | `tests/architecture/test_layers.py`, `make lint`, cobertura ≥85% | ci |
| RNF-14 | `tests/unit/test_local_filesystem_storage.py`, `tests/unit/test_managed_services.py`, `tests/integration/test_database_cache.py` | test |
| RNF-15 | `docker-compose.dev.yml` (worker Celery, fase 2; activado por ADR-026, T-252): `tests/integration/test_issuance_task.py` (reintentos, bloqueo, visibility_timeout). Benchmark de 5.000 certificados en 4 lotes con 1/2/4 workers (iteración 45): escala 1,8x y 2,9x, por debajo de lo lineal con 4 | inspect, test |
| RNF-16 | Compatibilidad de navegadores (manual) | inspect |
| RNF-17 | `frontend/messages/es-PE.json`, `tests/unit/**` | unit-fe |
| RNF-18 | `docker-compose.dev.yml` (healthchecks) | inspect |
| RNF-19 | Procedimiento de respaldo (operación) | inspect |
| RNF-20 | `docs/compliance/` (mapeo ISO 27001) | inspect |
| RNF-21 | `tests/api/test_auth.py` | test |
| RNF-22 | `tests/api/test_auth.py` | test |
| RNF-23 | `frontend/lib/auth.tsx`, `tests/unit/lib/auth.test.tsx`, `tests/api/test_auth.py` (path de cookies con `APP_BASE_PATH`, T-238) | unit-fe, test |
| RNF-24 | `tests/integration/test_public_privacy.py` | test |
| RNF-25 | `tests/integration/test_public_rate_limit.py` | test |
| RNF-26 | Alertas de anomalías (operación) | inspect |
| RNF-27 | `backend/config/settings/prod.py` (TLS/HSTS) | inspect |
| RNF-28 | Secretos por env/vault (`config/settings/base.py`) | inspect |
| RNF-29 | `tests/api/test_auth.py` | test |
| RNF-30 | `tests/unit/test_prod_settings.py`, `tests/api/test_auth.py`, `tests/unit/test_client_ip.py`, `frontend/tests/unit/lib/config.test.ts` | test |
| RNF-31 | `tests/api/test_templates.py` | test |
| RNF-32 | `tests/api/test_assets.py` | test |
| RNF-33 | `tests/integration/test_excel_ingestion.py` | test |
| RNF-34 | `tests/unit/test_local_filesystem_storage.py` | test |
| RNF-35 | `tests/unit/test_prod_settings.py`, `frontend/tests/unit/lib/security-headers.test.ts` (cabeceras del HTML, T-239), `tests/unit/test_install_script.py` (secretos y proxy HTTPS, T-264) | test, unit-fe |
| RNF-36 | Cifrado de PDFs sensibles (no implementado v1) | gap |
| RNF-37 | Retención de datos (operación) | inspect |
| RNF-38 | `tests/integration/test_uuid_v7.py` | test |
| RNF-39 | `tests/integration/test_email_sending.py` | test |
| RNF-40 | `tests/integration/test_email_settings.py`, `tests/api/test_email_settings.py` | test |
| RNF-41 | `tests/integration/test_email_log.py`, `tests/api/test_email_logs.py` | test |
| RNF-42 | `tests/unit/components/ui/PdfViewerDialog.test.tsx`, `tests/unit/components/admin/templates/editor/pdf-canvas.test.tsx`, `tests/unit/lib/config.test.ts`, `tests/unit/lib/api/resources/extra-resources.test.ts`, `tests/unit/app/verify/route.test.ts` (worker, assets y URLs bajo base path, T-240) | unit-fe |
| RNF-43 | `frontend/vitest.config.ts` (umbral 75%), CI | ci |
| RNF-44 | `tests/unit/components/data/pagination.test.tsx`, `tests/unit/components/public/HomeSearch.test.tsx` (desktop+móvil) | unit-fe |
| RF-24 | `tests/api/test_theme_settings.py`, `tests/api/test_theme_logo.py`, `tests/api/test_theme_logo_cache.py`, `frontend/tests/unit/components/admin/settings/branding-logo.test.tsx`, `frontend/tests/unit/lib/api/resources/theme.test.ts` | test |
| RF-25 | `tests/unit/test_institution_identity.py`, `tests/unit/test_pdf_metadata_configured.py`, `tests/api/test_institution_settings_api.py`, `tests/integration/test_issuance_metadata.py`, `tests/integration/test_email_sending.py` (correo configurado), `tests/unit/test_institution_contact.py`, `tests/unit/test_certificate_email_html.py` (pie de contacto), `tests/api/test_institution_contact_api.py` (vista previa), `tests/integration/test_email_html_send.py` (pie en el envío), `frontend/tests/unit/app/admin/settings/institution-page.test.tsx`, `frontend/tests/unit/components/admin/settings/certificate-email-preview.test.tsx` (vista Escritorio/Móvil), `tests/unit/test_certificate_email_text.py` (parte de texto plano), `tests/unit/test_certificate_email_html.py` (plantilla responsive y etiquetas), `frontend/tests/unit/components/public/Footer.test.tsx` y `frontend/tests/unit/app/layout.test.tsx` (nombre en pie y título), `frontend/tests/unit/components/admin/admin-nav.test.tsx` (enlace), `frontend/tests/unit/lib/public/server-api.test.ts` (consultas del servidor) | test |
| RNF-45 | `tests/unit/test_llm_wiki.py` (integridad y cobertura RF/RNF/INV/ADR/API/modelos de `docs/wiki/`), `frontend/tests/unit/wiki/routes.test.ts` (rutas del frontend) | test |
| RF-26 | Parcial: reglas de dominio listas (`tests/unit/test_signature_domain.py`, T-267); Merkle listo (`tests/unit/test_merkle_tree.py`, T-268); PDF de la orden listo (`tests/unit/test_issuance_order_pdf.py`, T-270); servicio de la orden listo (`tests/integration/test_issuance_order_service.py`, T-273); API de firmantes y órdenes lista (`tests/api/test_issuance_orders_api.py`, T-275); emisión con orden lista (`tests/integration/test_issuance_with_order.py`, T-274); verificación pública con la orden lista (`tests/integration/test_public_order_verification.py`, T-277); bloqueo de la promoción listo (`tests/api/test_order_lock.py`, T-283); interfaz lista (`frontend/tests/unit/components/admin/signing/`, T-276); TSL oficial con caché y reintento lista (`tests/unit/test_trust_list.py`, `tests/unit/test_trust_list_cache.py`, `tests/unit/test_refresh_trust_command.py`, T-282); pendiente: prueba con TSL y DNIe reales | gap |
| RNF-46 | Pendiente: pruebas de PIN ausente en logs y auditoría, y de rechazo por certificado inválido (T-272, T-273) | gap |
| INV-15 | Parcial: orden, tope y repetidos (`tests/unit/test_signature_domain.py`, T-267, T-279), Merkle (`tests/unit/test_merkle_tree.py`, T-268) y restricciones y triggers de inmutabilidad de la orden y sus firmas (`tests/integration/test_signing_persistence.py`, T-269); pendiente: `tests/integration/test_issuance_order_service.py` y `tests/integration/test_issuance_signed_order.py` (T-273, T-274) | gap |
| INV-16 | Parcial: reglas de dominio (`tests/unit/test_signature_domain.py`, T-267), `UNIQUE` y `CHECK` del DNI y repositorio de firmantes (`tests/integration/test_signing_persistence.py`, T-269); pendiente: `tests/api/test_signers.py` (T-275) | gap |
| RNF-47 | Parcial: triggers y formatos en SQLite (`test_sqlite_invariants.py`, `test_db_enforcement.py`, `test_format_constraints.py`, T-291, T-295); sonda en D1 local (T-292); motor de D1 y atomicidad (`test_d1_backend.py`, `test_d1_flows.py`, `test_d1_http_transport.py`, `make test-d1-engine`, `make d1-flows`, T-293); pendiente: D1 real y *outbound handler* (T-292), suite SQLite (T-294) | gap |
