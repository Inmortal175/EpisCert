---
title: "Orden de emisión firmada con DNI electrónico (RF-26)"
type: concepto
tags: [firma, dnie, pades, reniec, rf-26, orden-de-emision]
source: ["docs/spec/03-requirements.md", "docs/spec/01-invariants.md", "docs/adr/ADR-027-dnie-pades-signing.md", "backend/apps/domain/signing/rules.py"]
---

# Orden de emisión firmada con DNI electrónico (RF-26)

En vez de firmar cada certificado, de 1 a 4 personas firman **una sola vez** con su DNI
electrónico una **orden de emisión** de la promoción. Con la orden autorizada, el sistema
genera todos los certificados de forma automática, como hoy. El sello visual institucional
sigue disponible como alternativa y respaldo (`signed_order_required`, por defecto
apagado).

## Estado

Especificación aceptada (ADR-027). Implementadas las reglas de dominio de firma (T-267).
Implementados también el árbol de Merkle (T-268), el renombrado a `order_already_authorized` (T-279), la persistencia con sus triggers (T-269) y el PDF de la orden (T-270) y el verificador PAdES (T-271). Pendientes el PDF de la orden, la validación de la
firma, el servicio, la emisión condicionada, la API, las pantallas y la verificación
pública (T-269 a T-278). El componente web de Firma Perú y el agente local están
bloqueados (T-280, T-281).

## Flujo

1. El administrador crea la orden sobre una promoción lista y define de 1 a 4 firmas y sus
   cargos. El sistema genera un PDF de una hoja con el resumen y el `data_root`.
2. Cada firmante descarga el PDF, lo firma con su DNIe (ReFirma PDF 1.6 probado: un
   archivo, un PIN) y lo sube.
3. El servidor verifica la firma (TSL de INDECOPI, vigencia, no repudio, OCSP/CRL de
   RENIEC, perfil PAdES y firmante autorizado) y que el PDF guardado sea prefijo exacto.
4. Con todas las firmas la orden queda autorizada y la emisión genera los certificados.
   Cada uno guarda su prueba de pertenencia al `data_root`.
5. Cambiar participantes, campos o plantilla anula la orden.

## Compromiso aceptado

El PDF de cada certificado no lleva su propia firma PAdES: la validez se apoya en la orden
firmada y en la prueba de pertenencia, que la verificación pública muestra (RN-26.30).

## Reglas de dominio (`apps/domain/signing/rules.py`)

- De **1 a 4 firmas** (`invalid_required_signatures`) y estados `unsigned`,
  `partially_signed`, `signed`.
- Orden estricto y sin repetir firmante (`signature_slot_out_of_order`,
  `signer_already_signed`, `order_already_authorized`).
- Firmante autorizado y designado (`signer_not_authorized`, `signer_not_designated`).
- Certificado vigente, no revocado, con no repudio y de una CA de confianza
  (`signer_certificate_invalid`, `signer_revocation_unknown`).
- Perfil: `ETSI.CAdES.detached` o `adbe.pkcs7.detached`, SHA-256 o más, RSA de 2048 bits
  o más y `signingCertificateV2` (`signature_profile_unsupported`).
- Sin sello de tiempo, la hora de firma es la de importación (`signed_at_source=system`).
- La vista pública solo muestra nombre, cargo, fecha y espacio; nunca DNI, ubicación ni
  datos del equipo.

Relacionados: [[conceptos/auditoria]], [[conceptos/verificacion-publica]], [[conceptos/emision-por-lote]].

## PDF de la orden (`apps/domain/signing/order_pdf.py`)

Una hoja A4 determinista: mismo contenido, mismos bytes (RNF-03). Muestra entidad, código,
promoción, tipo de certificado, fecha, cantidad de participantes, versión y huella de la
plantilla y la raíz de los datos, más un recuadro por cada firma (de 1 a 4; el 4 en
cuadrícula de 2x2) con su cargo y el firmante designado. No lleva scripts ni acciones y
termina en `%%EOF`, para que las firmas se añadan como actualizaciones incrementales. Los
textos largos se recortan con puntos suspensivos para no invadir los recuadros.

## Verificador de la firma (`apps/infrastructure/signing/pades_verifier.py`)

Usa pyHanko. Dado el PDF guardado y el PDF firmado que sube el usuario, comprueba que el
primero sea prefijo exacto del segundo, que haya exactamente una firma nueva, que todas las
firmas sean íntegras, que la última cubra todo el archivo y que el perfil sea aceptado.
Devuelve un `SignatureReport` (DNI, nombre, huella y vigencia del certificado, cadena
incrustada). No evalúa confianza ni revocación: eso es T-272.

## Confianza del certificado (`apps/infrastructure/signing/certificate_trust.py`)

`PyHankoCertificateTrust` convierte un `SignatureReport` en `SignerCertificateInfo`: la cadena
debe llegar a una raíz cargada de un directorio (`load_trust_roots`, PEM o DER) y la
revocación se toma de CRL/OCSP; si no se puede comprobar queda en `None` y el dominio
rechaza con `signer_revocation_unknown` salvo tolerancia explícita. T-282: TSL XML
de INDECOPI, caché/reintento y guardar la consulta con la firma.
