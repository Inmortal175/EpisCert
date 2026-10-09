# ADR-024 — Estrategia de configuración de branding (color + logo)

**Estado**: Aceptado
**Fecha**: 2026-10-09
**Decisores**: Arquitecto, Producto, Equipo Frontend/Backend
**Requisitos afectados**: RF-24, US-11, INV-13

---

## Contexto

El usuario pidió una **identidad visual configurable**: color primario + logo, de
propósito general (sin hardcodear colores institucionales), editable desde la
interfaz admin. Se plantearon tres estrategias diferentes.

## Opciones evaluadas

### Opción 1: Client-side useEffect + provider (rechazada)

**Descripción:** Fetchear la configuración en un cliente Provider (en
`layout.tsx` o una rama superior), inyectar el color en un contexto global y
aplicarlo vía `useEffect` en cada componente.

**Problemas:**
1. **Flash of Unstyled Content (FOUC)**: el color default se renderiza en SSR,
   luego el cliente lo sobrescribe → parpadeo visible, mala UX.
2. **Overhead de Provider**: añade una capa de reactividad (React Query +
   contexto) solo para cambiar dos CSS variables, overkill en SSR.
3. **Tiempo de carga**: el fetch en el cliente retarda la aplicación de color
   (lag vs SSR inline).

### Opción 2: SSR inline (aceptada) ✅

**Descripción:** Fetchear el color en `layout.tsx` (Server Component) con
timeout corto (300ms) y fallback default, luego inyectar un `<style>` inline
**antes** de renderizar el árbol de componentes.

**Ventajas:**
1. **Sin FOUC**: el HTML que envía el servidor ya contiene el color correcto.
2. **Cero latencia**: el color está disponible sin esperar a JavaScript.
3. **Fallback silent**: si el fetch falla o tarda, se usa el default profesional
   (#2563eb) sin error audible.
4. **Simplicidad**: no requiere Provider, contexto ni hooks de sincronización.

**Desventajas:**
- Si el color cambia en vivo en admin, tarda hasta el siguiente SSR (no hay
  "hot reload" en el cliente). Solución futura: una mutation con
  `revalidatePath()` de Next.js (out of scope hoy).

### Opción 3: Híbrida (cliente + SSR) (considerada, no elegida)

Se consideró combinar SSR para el paint inicial + useEffect para actualizaciones
en vivo. Conclusión: **innecesaria hoy** porque:
- El FOUC se resuelve con SSR inline.
- Los cambios de color son raros (en admin, no en cada navegación).
- La complejidad del código crece sin beneficio real.

**Decisión: Opción 2 (SSR inline).**

---

## Almacenamiento del logo: FK + endpoint público acotado

### Problema: Exponibilidad del AssetViewSet

El modelo natural es: `ThemeSettings.logo_asset = ForeignKey(Asset, ...)` y
servir vía `GET /assets/{id}/content`. **Pero:** ese endpoint hoy está
protegido con `IsAuthenticated` por defecto (porque los assets pueden ser
firmas/sellos privados de plantillas).

Si abriéramos la URL a `AllowAny`, filtraríamos **todos** los assets sin
autenticación (enumerable). Si dejamos `IsAuthenticated`, el logo no se carga
en páginas públicas (inicio, verificación).

### Solución: Endpoint público acotado sin parámetro ID

Crear `GET /public/theme-settings/logo` que:
1. Devuelve el logo **del singleton** `ThemeSettings(id=1)` (nunca un ID
   arbitrario en la URL).
2. Nunca expone una lista ni enumera.
3. Se cachea inmutable por 1 año (`Cache-Control: immutable`).

**Patrón existente:** `PublicCertificateDownloadView` sigue el mismo principio
(resuelve el certificado desde el token, no acepta un `certificate_id` genérico
en la URL).

---

## Contraste de color y legibilidad (WCAG)

### Decisión: Calcular el foreground dinámicamente

Se implementó `lib/theme/contrast.ts` con WCAG 2.0 luminancia relativa:

```
L = 0.2126 × Rs + 0.7152 × Gs + 0.0722 × Bs
```

Retorna:
- `#ffffff` (blanco) si el fondo es oscuro (L < 0.179).
- `#000000` (negro) si el fondo es claro (L ≥ 0.179).

**Por qué no:**
- Usar librerías externas (ej. `color-contrast-checker`) para mantener el
  bundle pequeño.
- Precalcular una tabla de colores: el usuario puede meter cualquier hex, no
  solo un conjunto fijo.

---

## Tokens de color estáticos vs dinámicos

### Decisión: `--success` queda independiente de `--primary`

Se agregaron `--success` y `--success-foreground` como **tokens estáticos** en
`globals.css` (verde fijo, #566F36 en light mode, variante en dark mode).

**Justificación:**
- "Verificado = verde" es una **convención de estado/accesibilidad** (WCAG,
  expectativa del usuario), no parte de la marca.
- El cliente **no pidió** cambiar el verde; solo color primario + logo.
- El verde se usa en badges de estado (`<Badge status="issued">`), no en el
  branding principal.

**Decisión:** Lo configurable es `--primary` y `--primary-foreground`. Todo lo
demás (`--success`, `--destructive`, `--accent`) se mantiene como **design
tokens estáticos** en el archivo global.

---

## Especificaciones accionables

1. **Backend:**
   - Singleton `ThemeSettings` con `CheckConstraint(id=1)`.
   - `primary_color` con `RegexValidator(r"^#[0-9A-Fa-f]{6}$")`.
   - `logo_asset` FK a `Asset` (null=True).
   - Vistas públicas: `GET /public/theme-settings` (color + logo_url),
     `GET /public/theme-settings/logo` (binario, immutable 1 año).

2. **Frontend SSR:**
   - `app/layout.tsx` fetchea `getPublicThemeSettings()` con timeout 300ms.
   - Inyecta `<style>{--primary, --primary-foreground}</style>` inline.
   - Fallback: `#2563eb` (azul profesional) + `#ffffff`.

3. **Frontend Admin:**
   - `/admin/settings/branding` con `BrandingSettingsForm`.
   - Color picker nativo + input hex + preview en vivo.
   - Logo placeholder (v2).

4. **Caché:**
   - `GET /public/theme-settings` revalida cada 60s (Next.js SSR).
   - `GET /public/theme-settings/logo` caché inmutable 1 año.

---

## Consecuencias

### Positivas
- **Cero FOUC**: color disponible al primer paint.
- **Seguridad:** logo no enumerable; endpoint acotado.
- **Rendimiento**: SSR eliminó overhead de cliente.
- **Simplicidad**: no requiere Provider ni hooks de sincronización.

### Negativas
- **Latencia de cambios en vivo:** si el admin cambia el color, los SSR
  anteriores siguen viendo el viejo hasta que el cliente revalidate (60s por
  defecto). Solución futura: `revalidatePath()` explícito en la mutation de
  PUT.
- **Reliance on SSR availability:** si el backend cae durante la construcción
  (build time), caerá silencioso al default. Aceptable para un sistema interno.

---

## Referencias

- `backend/apps/persistence/models/theme_settings.py` — modelo singleton.
- `backend/apps/api/views/theme_settings.py` — vistas públicas + admin.
- `frontend/app/layout.tsx` — SSR injection.
- `frontend/lib/theme/contrast.ts` — WCAG luminancia.
- ADR-011 — defensa de endpoints públicos (analogía: logo vs assets
  enumerables).
- ADR-013 — arquitectura limpia (modelo en persistence, puertos en domain).
