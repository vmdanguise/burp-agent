# Persistencia del historial de ataques

Burp Suite **Community no guarda proyectos ni proxy history** entre sesiones. Por eso
esta capa de persistencia vive **fuera de Burp**: el agente escribe todo a disco
mientras opera, y queda reconstruible y auditable.

## Que se guarda y donde

```
pentest-agent/
├── logs/
│   ├── INDEX.md                      # indice legible de todas las sesiones (se versiona SOLO la plantilla)
│   ├── sessions/
│   │   └── 2026-12-10T14-30-00Z_cidi.cba.gov.ar.jsonl   # 1 linea JSON por accion  [NO versionado]
│   └── pentest-mcp-data/             # ledger de evidencia propio de pentest-mcp   [NO versionado]
├── captures/
│   └── <sesion>/
│       ├── 0001-GET-cidi.cba.gov.ar.http   # request+response crudo  [NO versionado]
│       └── ...
├── evidence/                         # capturas, exports, PoC confirmados  [NO versionado]
└── reports/                          # informes finales (md/pdf/json)      [NO versionado]
```

> **Versionado:** se versiona la **estructura** (carpetas con `.gitkeep`), las
> **plantillas** y el **esquema** (este archivo + `logs/INDEX.template.md`). La
> **evidencia real** (JSONL de sesiones, capturas, reports) queda **fuera del repo**
> por `.gitignore`, porque puede contener cookies de sesion, tokens y datos del target.
> Decision: *logs sensibles fuera del repo; esquema y plantillas dentro.*

## Formato del historial de acciones — JSONL

Una sesion = un archivo `logs/sessions/<timestamp>Z_<target>.jsonl`.
Cada linea es un objeto JSON (una **accion**):

```json
{"ts":"2026-12-10T14:30:05Z","seq":1,"session":"2026-12-10T14-30-00Z_cidi.cba.gov.ar","action":"session_start","target":"cidi.cba.gov.ar","engagement_id":"cidi-2026-12","note":"RoE confirmadas; allowlist OK"}
{"ts":"2026-12-10T14:31:10Z","seq":2,"session":"...","action":"mcp_call","tool":"burp.send_http1_request","target":"cidi.cba.gov.ar","request_ref":"captures/<sesion>/0001-GET-cidi.cba.gov.ar.http","status":200,"result":"ok"}
{"ts":"2026-12-10T14:32:00Z","seq":3,"session":"...","action":"finding","target":"cidi.cba.gov.ar","severity":"medium","title":"Falta header X-Frame-Options","evidence_ref":"captures/<sesion>/0001-GET-cidi.cba.gov.ar.http","validated":true}
{"ts":"2026-12-10T15:05:00Z","seq":40,"session":"...","action":"session_end","target":"cidi.cba.gov.ar","summary":"3 hallazgos (1 med, 2 low). Sin acciones destructivas."}
```

### Campos comunes

| Campo | Obligatorio | Descripcion |
|---|---|---|
| `ts` | si | Timestamp UTC ISO-8601 |
| `seq` | si | Numero de secuencia incremental dentro de la sesion |
| `session` | si | Nombre del archivo de sesion (sin extension) |
| `action` | si | `session_start` \| `mcp_call` \| `finding` \| `note` \| `error` \| `session_end` |
| `target` | si | Host afectado (debe estar en la allowlist) |

### Campos por tipo de accion

- **mcp_call:** `tool`, `request_ref` (ruta al .http crudo), `status`, `result`.
- **finding:** `severity` (`info`/`low`/`medium`/`high`/`critical`), `title`,
  `evidence_ref`, `validated` (bool).
- **error:** `tool`, `message`.
- **session_start:** `engagement_id`, `note`.
- **session_end:** `summary`.

## Captura de requests/responses crudas

Como Community no persiste el proxy history, cada request relevante enviada via el
MCP `burp` se guarda tambien como archivo `.http` en `captures/<sesion>/`:

```
### 0001  2026-12-10T14:31:10Z  GET https://cidi.cba.gov.ar/portal-publico/
>>> REQUEST
GET /portal-publico/ HTTP/1.1
Host: cidi.cba.gov.ar
User-Agent: ...

<<< RESPONSE
HTTP/1.1 200 OK
Content-Type: text/html
...
```

El JSONL referencia el archivo con `request_ref`, asi el historial estructurado y la
evidencia cruda quedan enlazados.

## Como consultar / reconstruir el historial

- **Timeline de una sesion:**
  `python scripts/log_tools.py timeline logs/sessions/<sesion>.jsonl`
- **Solo hallazgos:**
  `python scripts/log_tools.py findings logs/sessions/<sesion>.jsonl`
- **Regenerar el indice Markdown de todas las sesiones:**
  `python scripts/log_tools.py index`
- **A mano:** cada `.jsonl` es texto; `Get-Content ... | ConvertFrom-Json` en PowerShell,
  o `jq` en bash.

## Herramienta de apoyo

`scripts/log_tools.py` ofrece un logger (`append`) y utilidades de consulta
(`timeline`, `findings`, `index`). El agente lo usa para escribir acciones de forma
consistente y para regenerar `logs/INDEX.md`.
