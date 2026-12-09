# secop-panel

**English summary.** A public-procurement dashboard built as a portfolio piece for an *AI-Powered Web
Engineer (Next.js + Django)* profile. A Django 5 + Django REST Framework API serves real SECOP II
(Colombia) tender data from datos.gov.co, with filtering, pagination, aggregate statistics, an OpenAPI
schema and Swagger docs. A Next.js 15 (App Router, strict TypeScript) front end renders search, detail
and statistics pages. A custom Python MCP server (`backend/mcp_bridge/`) exposes the API as tools so an AI
agent can query it. Everything below was executed; numbers in "Métricas reales" come from the last run.
Honest limitations are listed at the end (notably: GitHub Actions never ran, no push was made).

---

## Qué es

Panel web de contratación pública abierta: procesos de SECOP II publicados por entidades de Medellín y
Bogotá (dataset `p6dx-8zbt` de datos.gov.co). Tiene tres piezas:

| Pieza | Carpeta | Tecnología |
|---|---|---|
| API REST + importador | `backend/panel/` | Django 5.2, DRF, django-filter, drf-spectacular |
| Puente MCP para agentes de IA | `backend/mcp_bridge/` | SDK oficial `mcp` 2.x (`MCPServer`) |
| Interfaz web | `frontend/` | Next.js 15, React 19, TypeScript estricto |

Es la segunda demo del portafolio; la primera es `secop-agente` (agente con RAG + MCP sobre SQLite).
Este repositorio **no depende** de aquel en tiempo de ejecución: trae su propia semilla de datos.

## Arquitectura

```mermaid
flowchart LR
    subgraph Fuente
        S[datos.gov.co<br/>Socrata p6dx-8zbt]
    end
    subgraph Backend [backend/ - Django]
        I[importar_secop<br/>reintentos + depuración]
        F[(FuenteSecop<br/>interfaz)]
        DB[(SQLite dev<br/>Postgres prod)]
        API[API REST /api/<br/>procesos, entidades,<br/>estadisticas, salud]
        DOC[/api/docs/ + OpenAPI/]
        MCP[mcp_bridge<br/>servidor MCP stdio]
    end
    FE[frontend/ Next.js<br/>SSR: búsqueda, detalle, estadísticas]
    AG[Agente de IA<br/>Claude, etc.]

    S -->|HTTP| F --> I --> DB
    DB --> API
    API --> DOC
    FE -->|fetch servidor| API
    AG -->|MCP stdio| MCP -->|HTTP| API
    DOC -. openapi.yaml .-> FE
```

Flujo de datos: `importar_secop` lee Socrata a través de la interfaz `FuenteSecop` (así las pruebas
simulan datos.gov.co sin red), normaliza y depura cada fila y hace *upsert* idempotente. La API solo lee.
El front genera sus tipos desde `backend/openapi.yaml` (`npm run types`). El puente MCP **no toca la base**:
llama a la misma API REST que el front, de modo que hereda su validación y sus topes.

## Cómo correrlo

Requisitos: Python 3.13 y [`uv`](https://docs.astral.sh/uv/), Node 24 y npm. Docker es opcional.

### A. Local (sin Docker)

```bash
# 1) Backend (terminal 1)
cd backend
uv sync
export DJANGO_DEBUG=1                      # en PowerShell: $env:DJANGO_DEBUG="1"
uv run python manage.py migrate
uv run python manage.py cargar_semilla     # 60 procesos reales incluidos en el repo (reproducible)
# o bien datos frescos desde datos.gov.co (≈ 35 s para 5.000 filas):
# uv run python manage.py importar_secop --desde 2026-01-01 --max-filas 5000
uv run python manage.py runserver 8000     # API en http://localhost:8000/api/  ·  docs en /api/docs/

# 2) Frontend (terminal 2)
cd frontend
npm ci
npm run dev                                # http://localhost:3000  (API_URL por defecto: http://localhost:8000/api)
```

Sin `DJANGO_DEBUG=1` el backend exige `DJANGO_SECRET_KEY` (no hay clave en el repo).

### B. Docker Compose (backend + frontend + Postgres)

```bash
cp .env.example .env     # rellena POSTGRES_PASSWORD y DJANGO_SECRET_KEY con valores propios
docker compose up --build
# front: http://localhost:3000   API: http://localhost:8000/api/   docs: http://localhost:8000/api/docs/
```

`SEED_ON_START=1` (por defecto) carga la semilla al arrancar. Para datos completos:
`docker compose exec backend python manage.py importar_secop`.

### C. Puente MCP (para un agente de IA)

```bash
cd backend
PANEL_API_URL=http://localhost:8000/api uv run python -m mcp_bridge
```

Configuración de ejemplo para un cliente MCP (Claude Desktop / Claude Code):

```json
{ "mcpServers": { "secop-panel": {
    "command": "uv", "args": ["run", "--directory", "RUTA/secop-panel/backend", "python", "-m", "mcp_bridge"],
    "env": { "PANEL_API_URL": "http://localhost:8000/api" } } } }
```

Herramientas: `buscar_procesos` (texto + filtros, `limite` ≤ 20), `detalle_proceso` (id exacto),
`estadisticas_entidad`. Más un *prompt* `analizar_contratacion`.

### D. Calidad y pruebas

```bash
cd backend  && uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run pytest --cov && uv run pip-audit
cd frontend && npm run lint && npm run typecheck && npm run test:cov && npm run build && npm audit
cd frontend && npx playwright install chromium && npm run e2e   # levanta backend con semilla + front compilado
```

## Decisiones de diseño

- **Servicio externo tras una interfaz** (`FuenteSecop`, `panel/servicios/fuente.py`): el importador no sabe
  si habla con Socrata o con un doble de pruebas. `SocrataHttp` implementa reintentos con *backoff*
  exponencial (429/5xx/red) y valida ciudad y fecha antes de armar la consulta.
- **Búsqueda portable**: `texto_norm` (objeto + descripción, minúsculas y sin tildes) se calcula al guardar y
  se filtra con `contains` por término (AND). Funciona igual en SQLite y Postgres; SQLite no ignora
  mayúsculas fuera de ASCII, por eso no se usa `icontains` directo sobre el texto original.
- **API de solo lectura y pública**: sin autenticación, sin sesiones ni cookies; `ReadOnlyModelViewSet`
  (POST/PUT/PATCH/DELETE → 405, probado). Por eso CSRF no aplica y se silencia `security.W003` con comentario.
- **Estadísticas con los mismos filtros** que la lista: reutiliza `ProcesoFilter`, de modo que el tablero y
  el puente MCP pueden segmentar (p. ej. `?ciudad=bogota`).
- **Puente MCP sobre la API, no sobre la base**: una sola superficie validada. El servidor se construye con
  `crear_servidor(panel)` para inyectar un cliente en pruebas.
- **Importes como cadenas decimales** (`DecimalField`; DRF los serializa como `"8437500.00"`) para no perder
  precisión; el front los formatea con `Intl`.
- **Front sin cliente de estado ni librería de gráficos**: páginas de servidor (RSC) que leen la URL; los
  filtros son un `<form method="get">` (funciona sin JS y la búsqueda es compartible); los gráficos son listas
  HTML/CSS accesibles. Único componente de cliente: el interruptor de modo oscuro.
- **Tipos generados** del esquema OpenAPI (`openapi-typescript`); CI comprueba que `openapi.yaml` esté al día.
- **Semilla**: 60 procesos reales (30 por ciudad, una entidad distinta cada uno) extraídos de una descarga
  previa del mismo dataset, guardados en `backend/panel/semilla/procesos_semilla.json` con el formato crudo de
  Socrata, de modo que `cargar_semilla` ejercita el mismo código de normalización que `importar_secop`.

## Seguridad

- Sin secretos en el repo: `DJANGO_SECRET_KEY` obligatoria fuera de `DJANGO_DEBUG`; `.env` ignorado por git;
  `.env.example` sin valores; compose falla si faltan (`${VAR:?}`). Token Socrata opcional por entorno.
- Validación en el borde: rangos de valor, fechas solo ISO `AAAA-MM-DD`, longitud máxima de texto (200),
  orden en lista blanca, `page_size` ≤ 100, `id_proceso` con expresión regular, y filtros parametrizados por
  el ORM (probado con una cadena de inyección SQL).
- CORS restringido a los orígenes del front, métodos GET/HEAD/OPTIONS y sin credenciales; `ALLOWED_HOSTS`
  explícito; cabeceras `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, COOP; HSTS y redirección
  HTTPS activables con `DJANGO_HTTPS=1` detrás de TLS. El front añade cabeceras equivalentes.
- Limitación de tasa DRF para anónimos (`API_THROTTLE_ANON`, 120/min por defecto; el endpoint de salud queda exento).
- Contenedores con usuario no root (UID 10001 en el backend, `node` en el front).
- Privacidad: solo se piden campos de proceso y entidad; **nunca** los de proveedores/adjudicatarios. Se
  eliminan correos y números largos (posibles cédulas/teléfonos) del texto libre.
- `pip-audit` y `npm audit` sin hallazgos (ver métricas).

## Métricas reales (última ejecución, 2026-12-09, Windows 11, Python 3.13.15, Node 24.14)

| Qué | Resultado |
|---|---|
| Pruebas backend (pytest) | **94 pasan**: modelos, filtros, paginación, estadísticas, importador con HTTP simulado (respx), seguridad, configuración, puente MCP (incluye un proceso real por stdio) |
| Cobertura backend (pytest-cov, con ramas) | **98,38 %** (umbral exigido: 85 %) |
| ruff (lint + format) / mypy `strict` + django-stubs | limpios / `Success: no issues found in 36 source files` |
| pip-audit | `No known vulnerabilities found` |
| Pruebas front (Vitest + Testing Library) | **32 pasan** (17 de componentes, 15 de utilidades y cliente de API) |
| Cobertura front (`lib/` y `components/`) | 97,05 % sentencias · 86,31 % ramas · 100 % funciones |
| ESLint / `tsc --noEmit` | limpios |
| `next build` | exitoso; First Load JS compartido 103 kB, ~107 kB por ruta |
| `npm audit` | 0 vulnerabilidades (ver nota del *override* de postcss en limitaciones) |
| e2e Playwright (Chromium) | **6 pasan** contra Django real con la semilla y el front compilado |
| Docker | las 2 imágenes **se construyeron** (backend 419 MB, frontend 415 MB); `docker compose up` con Postgres 17: los tres servicios quedaron `healthy`, `/api/salud/` → `{"estado":"ok","base_de_datos":"postgresql","procesos":60}`, front 200 |
| Datos | importación real: **5.000 procesos, 434 entidades**, 2.500 por ciudad, publicados del 2026-11-20 al 2026-12-02; SQLite de 6,07 MiB; ≈ 34 s en bajar de datos.gov.co. Semilla: 60 procesos / 60 entidades |
| Puente MCP contra la API real | `list_tools` → 3 herramientas; `buscar_procesos("vigilancia", Bogotá, limite=2)` → 2 de 2 resultados en la semilla |

Nota: «\$ 7,9 B» en el tablero usa la notación compacta de `es-CO`, donde B = billón (10¹²).

## Limitaciones honestas

- **GitHub Actions no se ejecutó**: no hay remoto ni push. `ci.yml` es la misma secuencia que corrí a mano
  (salvo `docker compose build` con valores de prueba), pero no está verificado en GitHub.
- **Pytest corre sobre SQLite**; Postgres se verificó solo con una prueba de humo manual en compose (búsqueda,
  filtros, estadísticas por mes y salud respondieron bien), no con la suite.
- **La búsqueda es por subcadena**, sin ranking: es más simple y portable que el FTS5/BM25 de `secop-agente`.
  En Postgres lo natural sería `pg_trgm` o búsqueda de texto completo.
- **Texto de la fuente**: `nombre_del_procedimiento` a veces contiene el nombre del contratista (vi una
  razón social en una fila real). Filtro correos y números largos, pero **no puedo detectar de forma fiable
  nombres de personas** en texto libre; no hay revisión humana de los 5.000 registros.
- **Ventana de datos corta** (≈ 2 semanas), así que «por mes» tiene dos puntos; el importador acepta `--desde`
  pero no pagina más allá del tope de filas por ciudad.
- **El front consulta la API desde el servidor** (RSC), por lo que CORS hoy solo protege a clientes de
  navegador futuros; está configurado y probado a nivel de cabeceras, no con una llamada real desde el navegador.
- **Con `loading.tsx`, una página de proceso inexistente responde HTTP 200** (Next ya envió el esqueleto
  antes de resolver `notFound()`); el contenido sí es «No encontrado». No lo he corregido.
- **Accesibilidad**: uso HTML semántico, etiquetas, foco visible, `aria-current`, `prefers-reduced-motion`
  y modo oscuro, pero no pasé axe/Lighthouse ni probé con lector de pantalla. Revisé a ojo capturas de
  escritorio (claro y oscuro); la de móvil no la inspeccioné.
- **Limitación de tasa**: configurada, pero desactivada en pruebas; no tiene prueba propia.
- **Puente MCP** probado con el cliente del SDK (en memoria y por stdio), no con un agente LLM real.
- El `overrides` de `postcss` en `frontend/package.json` fuerza una versión parcheada dentro de Next 15.5; es un
  parche frágil hasta que Next lo suba por su cuenta.
- Sin autenticación ni escritura por diseño; no hay caché ni despliegue en nube real (solo Docker local).

## Próximos pasos

- Ejecutar el workflow en GitHub y añadir el job de pruebas contra Postgres (servicio en Actions).
- Búsqueda de texto completo con ranking (Postgres FTS/`pg_trgm`) y filtro por tipo/estado en la interfaz.
- Importación incremental programada (cron/Celery) y mayor ventana histórica.
- Llamadas del navegador a la API (p. ej. autocompletado de entidades) usando el CORS ya preparado.
- Auditoría de accesibilidad con axe y pruebas visuales; despliegue en una nube con TLS (`DJANGO_HTTPS=1`).
- Probar el puente MCP con un cliente real (Claude Desktop) y publicar un recurso `secop://esquema`.

## Estructura

```
backend/   config/ (ajustes por entorno) · panel/ (modelos, filtros, vistas, servicios, comandos, semilla)
           mcp_bridge/ (servidor MCP) · tests/ · openapi.yaml · Dockerfile
frontend/  src/app (páginas) · src/components · src/lib (API, filtros, formato, tipos generados) · e2e/
.github/workflows/ci.yml · docker-compose.yml · .env.example
```

Datos: © entidades públicas colombianas, publicados como datos abiertos en datos.gov.co. Proyecto de
portafolio; no es un sitio oficial.
