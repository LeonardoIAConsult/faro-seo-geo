# Changelog

Todos los cambios notables de Faro SEO·GEO. Formato basado en
[Keep a Changelog](https://keepachangelog.com/es/1.1.0/).

## [0.2.8] — 2026-12-28

### Added
- **Citación:** el historial guarda el modelo de cada motor (`modelos`), no solo el de Gemini. Sirve para
  saber desde cuándo dos corridas dejan de ser comparables.

### Changed
- **Salud:** alarma si un motor falla en más de la mitad de las preguntas. Antes solo avisaba si fallaba en todas.
- **Salud:** el aviso de citación dice contra qué fecha compara, y el tablero usa la misma comparación de
  nota que el aviso.

### Fixed
- **Citación:** si todos los motores fallan teniendo key, el mensaje ya no pide poner la key. Si un motor
  falla por varias causas, se muestran todas.

## [0.2.7] — 2026-12-28

### Fixed
- **Salud:** si la citación por IA baja mientras todos los motores están caídos, `health_check.py` avisa
  cuando vuelven. Compara con la última corrida que sí midió, no con la que quedó sin dato.

## [0.2.6] — 2026-12-28

### Fixed
- **Salud:** `health_check.py` ya no avisa de una caída falsa cuando vuelve un dato que faltaba. Compara la
  nota solo con los componentes medidos en las dos corridas.
- **Salud:** la alarma de citación por IA exige que bajen las citas y también la tasa. Antes saltaba con
  menos citas aunque se hubieran medido menos preguntas y la tasa mejorara.

## [0.2.5] — 2026-12-28

### Fixed
- **GEO:** una pregunta que ningún motor respondió queda como «sin dato» y sale de la tasa de citación.
  Antes contaba como «ausente» y bajaba la tasa. `geo_learn.py` y el informe la tratan igual, y una
  corrida sin ninguna medición ya no puntúa como 0 en la nota de salud.

### Added
- **Salud:** `health_check.py` da la alarma si un motor de IA falla en todas las preguntas de la última
  corrida, aunque otro motor haya respondido.

## [0.2.4] — 2026-12-28

### Fixed
- **GEO:** si un motor (ChatGPT, Gemini o Perplexity) falla, `geo_citation.py` lo dice al terminar:
  qué motor, en cuántas preguntas y el tipo de error. Antes el fallo quedaba solo en el JSON y
  la corrida parecía completa.

## [0.2.3] — 2026-12-28

### Fixed
- **GEO:** el modelo de OpenAI por defecto pasa a `gpt-5-search-api`. OpenAI retiró
  `gpt-4o-search-preview` (responde HTTP 404), así que la medición en ChatGPT fallaba. Las
  mediciones de antes y después del cambio no son comparables. Si definiste `GEO_OPENAI_MODEL`
  con el modelo retirado, actualízalo.

## [0.2.2] — 2026-10-05

### Fixed
- **`health_check` ya no se cae en una instalación nueva.** Sin sitio configurado, `--no-build`
  terminaba con `SystemExit` por un chequeo opcional del sitio. Ahora esos chequeos se saltan.
- **La auditoría técnica ya no castiga páginas `noindex`** por el largo del título (por ejemplo,
  plantillas de correo que nunca salen en el buscador).

### Added
- **Alarma de copia local desfasada:** si la carpeta del sitio es un repo git y va detrás de
  `origin/main` según el último `git fetch`, `health_check` lo marca en rojo: el informe estaría
  auditando una versión vieja. Haz `git fetch` antes de correrlo para que la comparación sea actual.

## [0.2.1] — 2026-10-04

### Fixed
- **El tablero ya no dice "sano" con Google desconectado.** `health_check.py` marca ROJO si
  una fuente remota (Search Console, índice, GEO, YouTube, Analytics, Bing, Core Web Vitals,
  backlinks) pasa de `health.max_data_age_days` (9 por defecto), si la última corrida vino
  vacía, o si un token de Google ya no se puede renovar. `--no-tokens` salta esa comprobación.
- **Las rutinas desatendidas no se cuelgan.** Con `SEO_FORGE_UNATTENDED=1`, `gsc_pull` y
  `ga4_pull` fallan en segundos ante un token vencido en vez de abrir el navegador y esperar.
  `ga4_pull` ya no revienta con `RefreshError`.
- **GEO:** el modelo de Gemini por defecto pasa a `gemini-3.6-flash` (2.5-flash dejó de estar
  disponible para proyectos nuevos) y el informe registra el modelo que se usó de verdad.

### Added
- `reautorizar.py`: renueva los tres accesos de Google (Search Console, Analytics, YouTube)
  con un solo consentimiento.
- Directiva de Search Console: publicar la app OAuth ("En producción"). En estado "Prueba"
  Google vence los tokens a los 7 días.

## [0.2.0] — 2026-08-06

### Added
- **`doctor.py` — chequeo de conexiones + onboarding guiado.** Reporta por fuente
  (Search Console, Analytics, YouTube, Bing, Business Profile, PageSpeed) si está
  conectada, qué falta y el siguiente paso. `--probe` valida los tokens contra la
  API; `--next` da la única acción siguiente; `--json` para integración. Directiva
  `onboarding.md` (flujo de 0 a conectado).
- **`health_check.py` — watchdog de salud.** Corre el chequeo maestro, compara vs la
  corrida anterior y alarma (Telegram) si algo se rompe o el score cae.
- **Campaña de autoridad:** `citation_kit.py` (snippets citables con enlace canónico),
  `outreach_tracker.py` (CRM de link-building), `publish_optimize.py` (enlazado interno
  + IndexNow al publicar).

### Changed
- **Multi-tenant real:** la identidad de marca (URL, nombre, autor, dominio) ya no está
  hardcodeada en el código — se lee de la config. El motor corre en cualquier sitio
  cambiando solo `faro.config.json`.
- **195 tests** (antes 110). README al día (comando `doctor` en el quickstart).

### Fixed
- **Arranque roto:** el quickstart decía copiar a `faro.config.json` pero el motor leía
  otro nombre → la config del comprador no cargaba. Ahora `faro.config.json` se lee por
  defecto.
- **`gsc_pull.py` ya no crashea con un token OAuth expirado/revocado** — re-autoriza en
  el navegador en vez de reventar.

## [Unreleased] — 2026-07-29

### Fixed
- **`report_build.py` crasheaba (`KeyError: 'redirects'`) al auditar un sitio en
  frío** — cualquier sitio sin `vercel.json` (todo prospecto crawleado con
  `site_fetch`, todo sitio no-Vercel). El agregador accedía la clave por índice
  directo tras un `if redir:` que un dict nota-only pasaba. Ahora guarda por
  presencia de clave y degrada mostrando la nota del auditor. Rompía el caso de
  uso estrella "audita cualquier sitio". (`01d6504`)
- **`UnicodeEncodeError` en consola Windows (cp1252)** al imprimir emoji
  (`site_fetch` y demás scripts): el quickstart del README no seteaba
  `PYTHONUTF8=1`. Ahora `_common.py` fuerza UTF-8 en `stdout`/`stderr` al import
  (raíz, cubre todos los scripts). (`01d6504`)

### Changed
- Badge y menciones del README: 109 → **110 tests**. (`270beb9`)

## [0.1.0] — 2026-07-29

### Added
- **Motor Faro SEO·GEO** — posicionamiento SEO clásico + GEO (citación por IA):
  auditoría técnica, on-page, schema, enlaces internos, Core Web Vitals,
  keywords/clusters, YouTube, redes, SEO local (GBP), datos reales
  (Search Console/GA4/Trends), Salud SEO 0–100 e informe priorizado. (`42fdd69`)
- **`site_fetch`** — crawler educado (mismo dominio, respeta robots.txt) para
  auditar cualquier sitio (cliente/prospecto) en frío sin tener su código.
  (`fc8f82c`)

### Security
- Fixes de auditoría cyber-neo: path traversal, SSRF, XML-bomb; `.gitignore`
  para tokens. (`0a44682`)

### Supply chain
- `requirements.lock` con versiones fijas + hashes SHA-256 para install
  reproducible y verificado. (`f979252`)
