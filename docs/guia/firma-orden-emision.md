# Guía: firmar la orden de emisión con DNIe

Para quién: el administrador que emite certificados y las personas autorizadas a firmar (1 a 4 por orden).
Referencia: RF-26, RN-26.1..RN-26.30.

## Antes de empezar (una sola vez)

1. En **Firma de órdenes** (`/admin/signing`), registra a cada firmante con su DNI y nombre. Solo ellos podrán firmar.
2. Decide el modo en la misma pantalla:
   - **Sin exigir orden firmada** (por defecto): la emisión funciona con el sello visual, como siempre.
   - **Exigir orden firmada para emitir**: ninguna promoción emite sin una orden autorizada.
3. El servidor necesita las raíces de confianza de RENIEC/INDECOPI (ver `docs/deploy/cloudflare.md`). Sin ellas, subir una firma responde «lista de confianza no disponible».

Si falla el lector, el DNIe o ReFirma, el administrador puede desactivar la exigencia y emitir con el sello visual: la emisión nunca depende del lector (RN-26.2).

## Paso a paso

1. **Crear la orden.** En la promoción (estado *lista*), panel «Orden de emisión»: elige cuántas firmas se requieren (1–4); para cada espacio puedes reservarlo a un firmante registrado («Firmante designado») o dejarlo en «Cualquiera registrado». Pulsa «Crear orden de emisión». Se genera un PDF de una hoja con el resumen del lote, no con datos personales.
2. **Descargar el PDF** («Descargar PDF») y llévalo al equipo del primer firmante.
3. **Firmar con ReFirma PDF 1.6** y el DNIe: abre el PDF, firma con el certificado de **firma** del DNIe, escribe el PIN y acepta la declaración. Guarda el PDF firmado.
4. **Subir el PDF firmado** en «PDF firmado». El sistema comprueba la firma, el certificado, su vigencia y que no esté revocado, y que el firmante esté registrado. Muestra «n de N firmas».
5. **Varias firmas.** Son **secuenciales**: la segunda persona firma el PDF que ya trae la primera firma (el que se descargó de nuevo o el que subió la primera). Una persona no puede firmar dos espacios.
6. Con todas las firmas la orden queda **Autorizada**. Ya puedes emitir desde la promoción; cada certificado queda ligado a la orden.

## Qué pasa si algo cambia

- Si agregas o editas un participante, o cargas otro Excel, la orden vigente se **anula** y se registra en auditoría (RN-26.9). Lo mismo ocurre si se publica una versión nueva de la plantilla del tipo de certificado, o se cambia la versión vigente: la orden firmó una plantilla concreta. Crea una orden nueva y vuelve a firmar. Las promociones ya emitidas por completo no se tocan.
- Como red de seguridad, si de todos modos la plantilla vigente no coincide con la de la orden al emitir, el lote se rechaza con «La plantilla vigente no es la que firmó la orden de emisión» (`order_template_mismatch`) y no se emite nada.
- Al emitir, cada fila se compara con lo firmado: una fila que no coincide falla sola con `order_data_mismatch` y no afecta al resto.
- Para anular a mano, usa «Anular orden» e indica el motivo (obligatorio).

## Errores frecuentes

| Mensaje | Causa y salida |
|---|---|
| El firmante no está autorizado | Su DNI no está registrado: regístralo en `/admin/signing`. |
| La firma no es válida / el PDF fue modificado | Se subió un PDF distinto del descargado o alterado. Descarga el de la orden y firma ese. |
| El certificado está revocado o vencido | El DNIe ya no es válido; debe firmar otra persona autorizada. |
| No se pudo comprobar la revocación | RENIEC no respondió. Reintenta; la tolerancia es una decisión explícita del administrador del servidor. |
| El PDF contiene scripts | Se rechaza por seguridad. Firma el PDF original sin editarlo. |
| Lista de confianza no disponible | Faltan las raíces de RENIEC/INDECOPI en el servidor. |

**PIN.** El PIN lo controla ReFirma y el DNIe: tras varios intentos fallidos, solo RENIEC puede desbloquearlo. El sistema nunca ve ni guarda el PIN.

## Qué ve el público

En la verificación de un certificado emitido bajo orden se muestra el código de la orden, quiénes firmaron (nombre, cargo y fecha), «n de N firmas» y si la prueba de pertenencia al lote es válida. Nunca se muestran DNI de firmantes ni datos del equipo. El PDF firmado se ofrece solo si ninguna firma declara lugar o contacto del firmante (RN-26.28).
