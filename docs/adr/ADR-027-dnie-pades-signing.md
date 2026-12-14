# ADR-027 — Firma digital con DNI electrónico: orden de emisión firmada

**Estado**: Aceptado (orden de emisión firmada, 2026-12-13)
**Fecha**: 2026-12-13
**Decisores**: Arquitecto, Producto
**Requisitos afectados**: RF-26, RNF-46, INV-15, INV-16, RF-09, RF-11, RF-12
**Controles ISO 27001**: A.5.17, A.8.5, A.8.15, A.8.24

---

## Decisión vigente (2026-12-13): orden de emisión firmada

**Estado: Aceptado.** Reemplaza la firma de cada certificado (agente local y canal
de exportar e importar PDFs), descritas más abajo como historial de la investigación.

**Por qué cambió.** Firmar y subir cada certificado va en contra de la emisión
automática por lote que ya existe, y las vías para automatizarlo no están
disponibles: la integración web de Firma Perú exige credenciales de la PCM
(`client_id` y `client_secret`) que la institución no puede obtener hoy, y el
protocolo del DNIe 3.0 no está documentado para un agente propio.

**Decisión.** Se firma **una sola vez** (o de 1 a 4 veces, en secuencia) una
**orden de emisión** de la promoción: un PDF de una hoja con el tipo de
certificado, la versión de plantilla, la cantidad de participantes y la raíz de
un árbol de Merkle (`data_root`) de los datos de cada participante. Con la orden
autorizada, la emisión sigue siendo automática. Cada certificado guarda su prueba
de pertenencia a esa raíz y la verificación pública la muestra.

- **Herramienta de firma**: cualquier firmador PAdES con DNIe. Probado con
  ReFirma PDF 1.6 (un archivo, un PIN y la declaración "ACEPTO").
- **Verificación en el servidor**: obligatoria y sin cambios: TSL de INDECOPI,
  vigencia, no repudio, OCSP/CRL de RENIEC, perfil aceptado (RN-26.25) y
  firmante autorizado. El servidor solo verifica; nunca firma ni recibe el PIN.
- **Emparejamiento**: la versión guardada del PDF de la orden es prefijo exacto
  del PDF firmado (actualizaciones incrementales).
- **Privacidad**: las hojas del árbol usan una sal privada por orden, para que
  una prueba pública no permita adivinar un DNI.
- **Respaldo**: `signed_order_required` (por defecto `false`). Apagado, la
  emisión es la actual con sello visual (RN-26.2).
- **Sin retroactividad**: la orden cubre solo participantes pendientes.

**Compromiso aceptado por el usuario (RN-26.30).** El PDF de cada certificado no
lleva su propia firma PAdES: Adobe no mostrará una firma dentro de cada
certificado. La validez se apoya en la orden firmada y en la prueba de
pertenencia, verificables en el sistema. Si una institución externa exigiera firma
dentro de cada PDF, se necesitaría el componente web de Firma Perú o un agente
(T-280, T-281, bloqueados).

**Capas.** `domain`: reglas de firma (hecho en T-267), árbol de Merkle y hoja
canónica. `application`: `IssuanceOrderService`. `infrastructure`: verificador de
firma PAdES y validador del certificado (TSL, OCSP, CRL). `persistence`:
`Signer`, `IssuanceOrder`, `OrderSignature` y campos `order_*` en `Certificate`.

**Alternativas descartadas.**
- Firmar cada PDF con el DNIe: es el flujo rechazado.
- Que el servidor firme cada PDF con una clave propia autorizada con un DNIe:
  exige un certificado institucional de RENIEC y guardar una clave privada en el
  servidor.
- Componente web de Firma Perú: sin credenciales de la PCM no se puede probar
  ni usar.

Lo que sigue (contexto, opciones, hallazgos y análisis de ReFirma) se conserva
como historial de la investigación, y sus resultados medidos siguen siendo la
base de RN-26.25 a RN-26.27.


## Contexto

El sistema firma hoy con un sello visual institucional (imagen). Se pide que
los certificados puedan firmarse digitalmente con el DNI electrónico (DNIe) de
RENIEC, con un lector de tarjetas inteligentes USB (PC/SC, CCID, ISO 7816
T=0/T=1), desde cualquier equipo, y que el modo actual siga como respaldo.

Restricciones:

- **La clave privada del DNIe no sale del chip.** La firma se calcula dentro de
  la tarjeta tras ingresar el PIN. El servidor no puede firmar por el usuario.
- **El stack corre en Docker** (AGENTS.md) y un contenedor no ve el lector USB
  del equipo del firmante. El lector solo es accesible desde el equipo local.
- La validez legal exige un certificado de firma de RENIEC (ECEP/EREP) vigente
  y no revocado. Que el DNIe del firmante tenga el certificado de firma activo
  es un requisito previo del usuario, no del sistema.

## Opciones consideradas

### A — Agente local con PC/SC (elegida)

Un programa pequeño en el equipo del firmante, con escucha solo en
`127.0.0.1`, que expone: estado del lector, lectura del certificado de firma y
"firmar este digest". El navegador lo invoca desde el panel.

- ✅ Funciona desde cualquier equipo con el agente instalado.
- ✅ El PIN se ingresa fuera del navegador y del servidor.
- ✅ Independiente del navegador; el lector estándar PC/SC basta.
- ⚠️ Exige instalar el agente en cada equipo de firma y proteger su puerto
  local (origen autorizado, pairing y token de corta vida, RN-26.12).

### B — Software oficial de RENIEC (ReFirma)

Delega la firma en una herramienta de RENIEC integrada con la web.

- ✅ Menos código propio de tarjeta.
- ❌ Depende de su disponibilidad, licencia y modo de integración, aún sin
  confirmar. Se evalúa en T-266 como alternativa si el agente no es viable.

### C — Extensión de navegador con Native Messaging

- ✅ Más segura que un puerto local.
- ❌ Más pesada de distribuir y mantener por navegador. Posible evolución de A.

## Decisión inicial (reemplazada por la orden de emisión)

Se adopta **A** por defecto, detrás de un puerto `SignerAgent` (dominio) para
poder cambiar a B o C sin tocar los casos de uso.

**Flujo (PAdES en dos fases, "interrupted signing")**:

1. El agente lee el certificado de firma del DNIe → el servidor lo valida
   (cadena RENIEC, vigencia, uso de clave, revocación, autorización).
2. El servidor prepara el PDF con un campo de firma reservado y calcula el
   digest de los atributos CMS a firmar (incluye `signing-certificate-v2`).
3. El agente firma el digest en la tarjeta (PIN local).
4. El servidor ensambla el CMS, lo incrusta como actualización incremental,
   **verifica** el PDF y recién entonces guarda y actualiza `pdf_sha256`.

**Pieza de firma**: se evalúa `pyHanko` por su soporte de firma externa. Su
adopción pasa por `dependency-management` (licencia MIT, versión fijada) y se
confirma en T-266.

**Capas (regla de dependencia)**:

- `domain`: `Signer`, `SignatureMethod`, `SignatureStatus`, puertos
  `SignerAgent`, `PdfSigner`, `CertificateValidator`. Sin Django.
- `application`: `CertificateSigningService` (por fila, idempotente, auditado).
- `infrastructure`: adaptador de `pyHanko`, validador de cadena/OCSP/CRL, cliente
  del agente.
- `persistence`: `Signer` (DNI único, huella del certificado) y campos
  `signature_method`, `signature_status`, `signed_at`, `signer_dni` en
  `Certificate`.
- El agente es un artefacto **aparte**, fuera del stack Docker. Su capa PC/SC
  queda tras una interfaz y se prueba con un lector simulado; la prueba con el
  lector real es manual (documentada en T-266).

## Redundancia y respaldo

- La emisión no depende del DNIe (RN-26.2). Sin lector o agente, el certificado
  nace con sello visual y `signature_status=unsigned`.
- La firma se puede reintentar por fila; un fallo no altera el certificado.
- Si la comprobación de revocación no responde, se rechaza (más seguro) salvo
  tolerancia configurada y auditada.

## Preguntas abiertas (se cierran en T-266)

1. ¿El DNIe del usuario tiene activo el certificado de firma y qué perfil
   (RSA/ECC) y APDU usa su versión de tarjeta?
2. ¿El PIN se pide en cada firma o una vez por sesión de tarjeta? Define si un
   lote es una sola autenticación o una por certificado (RN-26.15).
3. ¿Qué raíces e intermedias RENIEC se instalan como confianza y qué OCSP/CRL
   y TSA se usan?
4. ¿Se acepta PAdES-B-LT (con TSA) o basta PAdES-B-B?

## Varias firmas por certificado

Cada certificado requiere de 1 a 4 firmas (RN-26.16). Se firman en orden: cada
firma PAdES es una actualización incremental que cubre las anteriores, por lo
que no se pueden firmar en paralelo. El tope de 4 es una constante de dominio
pensada para el espacio visual del certificado y la logística de reunir a cada
firmante con su DNIe; no es un límite técnico de PAdES.

## Resultado de T-266 (2026-12-13, lector real, parcial)

Hecho en el host Windows, solo lectura, sin PIN, sin firmar y sin leer datos
personales:

- **Lector**: "Alcorlink USB Smart Card Reader" (USB VID 058F, PID 9540),
  servicio `SCardSvr` en ejecución, reconocido por el controlador CCID de
  Microsoft. Confirma que el lector de las fotos sirve por PC/SC sin instalar
  nada.
- **Tarjeta**: presente, protocolo T=1. ATR
  `3B DF 96 00 81 31 FE 45 80 73 84 21 E0 55 69 78 54 00 01 83 0F 90 00 F9`.
- **Comunicación APDU**: correcta. `SELECT MF` (3F00) responde `90 00` y
  `EF.ATR` (2F01) informa soporte de APDU extendidas (hasta 1539 bytes de
  comando), útil para enviar el hash y recibir el certificado.
- **Aplicaciones**: responde a la aplicación estándar de pasaporte electrónico
  (eMRTD, AID `A0000002471001`), cuyos datos son personales y no se leyeron.
  **No** respondió a PKCS#15 (`A000000063504B43532D3135`), IAS-ECC, IDPrime,
  OpenPGP ni a 5015/4401 (`6A 82`). `EF.DIR` no es legible (`6A 82`).
- **Windows**: no tiene minidriver para esta tarjeta ni certificados del DNI en
  su almacén; no hay software de RENIEC (ReFirma) instalado en el equipo.

**Conclusión**: el lector y el canal PC/SC funcionan. La aplicación de firma de
esta tarjeta usa un identificador propietario que no está en los estándares
probados, y no se puede firmar sin la documentación de RENIEC/fabricante o su
software. No se adivinan identificadores a ciegas.

### Hallazgos con ReFirma PDF 1.6 y DNI electrónico 3.0 (mismo día)

El usuario confirmó que la tarjeta es un **DNI electrónico 3.0** y que tiene
**ReFirma PDF 1.6** instalado (RENIEC, ClickOnce + JRE 8 propio en
`~/AppRENIEC`). Se inspeccionaron solo metadatos y logs técnicos; no se
descompiló ni se ejecutó nada de ReFirma.

- **ReFirma habla con la tarjeta con código propio** (`DniePeru1G/2G/3G`,
  `APDU`, `ChannelAPDU`, `V3Utils`), no con un módulo PKCS#11 ni un minidriver.
  Por eso Windows no ve certificados y no hay un módulo reutilizable. Un agente
  propio tendría que reimplementar el protocolo propietario del DNIe 3.0
  (ingeniería inversa), sin documentación de RENIEC y con un riesgo de
  licencia y de bloqueo de la tarjeta por intentos de PIN.
- **No tiene integración web**: sin invocador, sin protocolo URL registrado y
  sin servidor local. Sí ofrece **firma por lotes de carpetas** y verificación
  por lotes. Los PDFs firmados salen con el sufijo configurable (por defecto
  `[R]`).
- **Confianza (pregunta 3)**: la TSL oficial de INDECOPI
  (`https://iofe.indecopi.gob.pe/TSL/tsl-pe.xml`, 75 certificados, con
  integridad y vigencia verificadas) y las CRL de RENIEC
  (`crl.reniec.gob.pe` y `crl2.reniec.gob.pe`: `ecep`, `ecernep`, `caclass1..4`,
  raíz 5). La validación del servidor usará esas mismas fuentes.
- **Sello de tiempo (pregunta 4)**: ReFirma usa la librería DSS (PAdES) y su
  `tsa.properties` está vacío por defecto: sin TSA configurada, la firma es
  PAdES-B-B. Se confirma con el PDF de prueba.

### Decisión revisada (reemplazada por la orden de emisión)

Dos canales detrás del mismo puerto y de la **misma validación en el servidor**:

1. **Firma asistida con ReFirma PDF (primer canal, T-278).** El sistema exporta
   un ZIP con los PDFs a firmar; el firmante los firma por lote con ReFirma y el
   DNIe; el sistema importa los PDFs firmados. Es la vía soportada por RENIEC,
   funciona desde cualquier equipo que tenga ReFirma y el lector, y no toca el
   protocolo de la tarjeta.
2. **Agente local (T-273, aplazado).** Queda bloqueado hasta contar con la
   documentación o el SDK de RENIEC para el DNIe 3.0. No se hace ingeniería
   inversa.

Importar exige verificar, por cada PDF: (a) que la parte original coincide con
el PDF guardado (las firmas son actualizaciones incrementales, así que los bytes
previos no cambian), (b) que la firma verifica, y (c) cadena TSL, vigencia,
revocación y firmante autorizado (RN-26.6 a RN-26.8). Con varias firmas
(RN-26.16), el mismo ZIP circula por cada firmante en orden.

### Análisis del PDF firmado con ReFirma (DNIe 3.0, PDF de prueba sin datos reales)

Se firmó un PDF de 679 bytes con ReFirma PDF 1.6 y el resultado
(`prueba_t266[R].pdf`, 31 287 bytes) se analizó sin datos personales:

| Aspecto | Resultado |
|---|---|
| Formato | `SubFilter /ETSI.CAdES.detached`: firma PAdES (CAdES desacoplada) en un campo con `ByteRange` |
| Modo de añadido | **Actualización incremental**: el PDF original es prefijo exacto del firmado (verificado con `cmp`). Confirma el emparejamiento por prefijo (RN-26.22) y las firmas sucesivas (RN-26.18) |
| Algoritmos | Resumen SHA-256, firma RSA con clave de 2048 bits (`sha256WithRSAEncryption`) |
| Atributos firmados | `contentType`, `messageDigest`, `signingCertificateV2`. **Sin `signingTime`** |
| Sello de tiempo | **Ninguno** (sin atributos no firmados, sin `DocTimeStamp`). Perfil PAdES-B-B |
| Validación a largo plazo | Sin `/DSS` (sin LTV): la revocación debe consultarse al verificar |
| Cadena incrustada | Certificado del firmante y la CA intermedia `ECEP-RENIEC CA Class 2`. **La raíz `ECEP-RENIEC` no va incrustada**: sale de la TSL de INDECOPI |
| Certificado del firmante | Emitido por `ECEP-RENIEC CA Class 2`, válido hasta 2030, RSA 2048, uso de clave `Non Repudiation`, con `qcStatements` y políticas de RENIEC (`1.3.6.1.4.1.35300...`) |
| Revocación | OCSP `http://ocsp.reniec.gob.pe` y CRL en `crl.reniec.gob.pe` / `crl2.reniec.gob.pe`; AIA hacia `crt.reniec.gob.pe` |
| Firma visible | Un campo `Widget` con `Rect` propio; la posición la elige el usuario en ReFirma |
| Contacto / Ubicación | `ContactInfo = "ReFirma PDF 1.6"`; `Location` incluye el equipo y la IP del firmante (dato a no exponer en la verificación pública) |

**Respuestas a las preguntas abiertas**

1. **Certificado de firma activo**: sí; el DNIe 3.0 firmó con un certificado de
   no repudio de RENIEC.
2. **PIN por firma o por sesión (RN-26.15)**: ReFirma pidió el PIN **una vez**,
   y en un **lote de 3 PDFs también una sola vez** (ver "Prueba de lote").
3. **Raíces, OCSP/CRL y TSA**: TSL de INDECOPI para la raíz y las
   intermedias, OCSP y CRL de RENIEC; **TSA no configurada**.
4. **Perfil**: ReFirma entrega PAdES-B-B sin sello de tiempo.

**Consecuencias**

- El servidor valida con la raíz de la TSL y completa la cadena por AIA o TSL,
  porque la raíz no viaja en el PDF.
- Sin `signingTime` ni TSA, la hora de la firma no está probada por el firmante.
  El sistema guarda `signed_at` con la hora de importación y lo marca como
  "declarada por el sistema". Si hace falta prueba de la fecha, hay que
  configurar una TSA en ReFirma (pendiente de decidir con el usuario).
- La verificación pública no muestra `Location` ni datos del equipo.

**T-266 cerrada con la prueba de lote (abajo).**

## Consecuencias

- Se retiran WON'T-03 y WON'T-04.
- El PDF firmado cambia sus bytes: `pdf_sha256` se recalcula y los PDFs firmados
  se excluyen de `rerender_certificates` (INV-15).
- La CSP del panel permite `connect-src` al origen local del agente.

### Prueba de lote (ReFirma PDF 1.6, 3 PDFs en una carpeta)

- **PIN**: se ingresó **una sola vez** para los 3 archivos. Además ReFirma exige
  escribir la palabra "ACEPTO" en una declaración (opción
  `LicenseConfirmationOnSigning`), también una vez por lote.
- **Salida**: 3 PDFs `<nombre>[R].pdf`, cada uno con una firma
  `ETSI.CAdES.detached`, y los 3 conservan el original como prefijo exacto.
  Además genera un `reporteFirma-<fecha>.pdf` con el resumen del lote, que no es
  un certificado y no tiene firma.
- **Conclusión**: el canal con ReFirma es viable para promociones grandes: una
  autenticación por firmante y por lote (RN-26.15 resuelta). Con 3 firmantes, 3
  autenticaciones por promoción, sin importar cuántos certificados tenga.
- **Efecto en el diseño**: el importador debe ignorar con aviso los archivos que
  no emparejan con ningún certificado (como el reporte) sin fallar el lote, y no
  confiar en el sufijo `[R]` ni en el nombre (RN-26.22, RN-26.23).
- **Límite de la prueba**: eran copias idénticas de un PDF de 679 bytes. No
  mide tiempos con cientos de certificados reales.
