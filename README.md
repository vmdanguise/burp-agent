# burp-agent — Hacker ético agente para pentesting web responsable

Stack reproducible para conducir un **pentest web responsable** desde OpenCode/Orca,
manejando **Burp Suite** vía MCP, con un **agente "hacker ético"** que opera de forma
autónoma en los pasos técnicos pero **solo dentro de un scope autorizado por escrito**.

Como **Burp Suite Community no persiste** proyectos ni proxy history, este repo incluye
una **capa de persistencia propia**: el agente guarda a disco cada acción, request/response
y hallazgo (ver [Persistencia](#persistencia-historial-de-ataques)).

> ⚖️ **Legal, no negociable.** Usar **solo** contra sistemas con **autorización escrita
> previa** del dueño. "Sin pedir permiso técnico en cada paso" **NO** es "sin autorización
> legal del dueño del activo". El acceso no autorizado a sistemas es ilegal.

---

## Componentes

| Pieza | Qué es | Fuente |
|---|---|---|
| **Agente `ethical-hacker`** | Agent card de OpenCode con permisos y guardrails | [`agents/ethical-hacker.md`](agents/ethical-hacker.md) |
| **MCP `burp`** | MCP oficial de PortSwigger: driver de Burp vivo (HTTP, proxy history, Repeater/Intruder, Collaborator, scanner) | [PortSwigger/mcp-server](https://github.com/PortSwigger/mcp-server) — BApp "MCP Server" |
| **MCP `burp-analyzer`** | Análisis **offline** de exports XML de Burp (19 tools: endpoints, secrets, headers, vulns, curl, reportes) | [sklnhunt/burp-mcp-analyzer](https://github.com/sklnhunt/burp-mcp-analyzer) (vendored) |
| **MCP `pentest-mcp`** | Assessment con **engagement/scope gate** (nmap, httpx, ffuf, nuclei, nikto, gobuster, wordlists, reporte con ledger) | [DMontgomery40/pentest-mcp](https://github.com/DMontgomery40/pentest-mcp) (`npm: pentest-mcp`) |
| **Persistencia** | Logger JSONL + captura cruda + índice | [`scripts/log_tools.py`](scripts/log_tools.py), [`docs/persistence-schema.md`](docs/persistence-schema.md) |

### Elección de proyectos (por qué estos)

- **"MCP Server (oficial PortSwigger)"** → `PortSwigger/mcp-server`. Es exactamente la
  extensión ya instalada en Burp (`burp-mcp-all.jar`, SSE/Streamable HTTP en `:9876`).
  No es un MCP aparte que haya que "instalar de nuevo": se **registra como MCP remoto**
  del cliente apuntando a `http://127.0.0.1:9876/mcp`.
- **"burp-mcp-analyzer"** → `sklnhunt/burp-mcp-analyzer` (único proyecto con ese nombre
  exacto; 19 tools). Vendored en `vendor/burp-mcp-analyzer`.
- **"pentest-mcp"** → `DMontgomery40/pentest-mcp`. Hay varios repos llamados `pentest-mcp`;
  se eligió este por ser el publicado en **npm** (`pentest-mcp`), con **engagement/scope
  gate** nativo y diseño "authorized assessments" — el que mejor encaja con los guardrails
  éticos. Alternativas descartadas: `RamKansal/pentestMCP`, `openbashok/pentest-mcp`
  (Kali-only), `cyanheads/pentest-mcp-server` (solo metodología offline).

---

## Requisitos

- **Windows** con PowerShell (hay Git Bash para los `.sh`).
- **OpenCode** (y opcionalmente **Orca** como orquestador de worktrees/terminales).
- **Burp Suite** (Community o Pro) con la extensión **"MCP Server"** instalada desde el
  BApp Store (ya presente en este entorno como `D:/BURP SUITE/burp-mcp-all.jar`).
- **Java 17+** (para Burp / la extensión). Verificado: `java 17.0.15`.
- **Python 3.12** (para `burp-analyzer`). El repo trae un venv en `.venv/`.
- **Node.js ≥ 22** (para `pentest-mcp` vía `npx`). Verificado: `node v24`.

---

## Instalación

```powershell
# 1) Clonar
git clone https://github.com/vmdanguise/burp-agent.git
cd burp-agent

# 2) venv de Python + deps de burp-analyzer (pins verificados)
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3) Traer burp-mcp-analyzer (si no vino vendored)
git clone https://github.com/sklnhunt/burp-mcp-analyzer.git vendor/burp-mcp-analyzer

# 4) pentest-mcp: no requiere instalación previa; npx lo baja on-demand
npm view pentest-mcp version   # confirmar que resuelve

# 5) Config local
copy .env.example .env         # completar si hace falta
```

> ⚠️ Las rutas en `opencode.json` y en `agents/ethical-hacker.md` están absolutas a
> `D:/BURP SUITE/pentest-agent`. Si clonás en otra ruta, ajustalas.

---

## Forma de uso end-to-end: Orca + OpenCode + Burp Suite

### 1) Levantar Burp con el MCP Server

1. Abrir **Burp Suite**.
2. `Extensions → Installed`: confirmar que **"MCP Server"** está cargado (si no, Add → Java → `burp-mcp-all.jar`).
3. Pestaña **`MCP`**: tildar **`Enabled`**. Confirmar que escucha en `127.0.0.1:9876`.
4. En **Auto-Approved HTTP Targets** agregar el/los host(s) de la allowlist
   (p. ej. `cidi.cba.gov.ar`) para que el agente no quede bloqueado en el diálogo de
   aprobación de Burp en cada request.

El MCP de Burp queda en `http://127.0.0.1:9876/mcp` (Streamable HTTP) — así lo registra `opencode.json`.

### 2) Abrir OpenCode/Orca en este working dir

Los MCP de `opencode.json` se cargan **al iniciar OpenCode dentro de esta carpeta**:

```powershell
cd "D:\BURP SUITE\pentest-agent"
opencode            # TUI; toma ./opencode.json y levanta burp / burp-analyzer / pentest-mcp
```

Con **Orca**: crear/entrar a un worktree o contexto cuya working dir sea
`D:\BURP SUITE\pentest-agent` y spawnear ahí el agente de OpenCode, para que herede este
`opencode.json`.

Verificar que los MCP levantaron: `/mcps` en la TUI (deberían aparecer `burp`,
`burp-analyzer`, `pentest-mcp` conectados).

### 3) Invocar al agente ético

En OpenCode, con `agents/ethical-hacker.md` disponible, dirigir la tarea al subagente
`ethical-hacker` (p. ej. vía el orquestador/`@ethical-hacker`), por ejemplo:

```
Pentest responsable de https://cidi.cba.gov.ar/portal-publico/ según config/engagement.md.
Confirmá allowlist y RoE, registrá el engagement en pentest-mcp, logueá todo en logs/, y
generá el informe en reports/.
```

El agente opera **sin pedir confirmación técnica por paso** (permisos en la card), pero
se **detiene** si el target no está en `config/allowlist.txt` o falta la autorización en
`config/engagement.md`.

### 4) Flujo de un pentest responsable (paso a paso)

1. **Autorización y scope** — leer `config/engagement.md` + `config/allowlist.txt`.
2. **Registrar engagement** — `pentest-mcp.createEngagement` con `allowedTargets` = allowlist, ventana de tiempo y referencia de autorización (activa el scope-gate del MCP).
3. **Abrir sesión de log** — `logs/sessions/<ts>Z_<target>.jsonl` (`session_start`).
4. **Recon pasivo** — `burp` (proxy history), `pentest-mcp.httpxProbe/subfinderEnum`.
5. **Mapeo** — site map, superficie de ataque; capturas crudas a `captures/`.
6. **Pruebas activas acotadas** — PoC no destructivos vía `burp.send_http1_request` y sondas de `pentest-mcp` (`nucleiScan`, `ffufScan`, `nikto`…).
7. **Validación** — confirmar manualmente cada hallazgo antes de reportarlo.
8. **Reporte** — export XML de Burp → `burp-analyzer.generate_report`, y/o `pentest-mcp.createClientReport` con `recordIds`. Informe final a `reports/`.
9. **Cierre** — `pentest-mcp.closeEngagement`, `session_end` con resumen, `log_tools.py index`.

---

## Guardrails éticos (en `agents/ethical-hacker.md`)

1. **Allowlist de targets** con autorización escrita previa (`config/allowlist.txt`; editable). Inicial: `cidi.cba.gov.ar`.
2. **Nada destructivo**: sin DoS/stress, sin borrar/modificar/exfiltrar datos, sin fuerza bruta agresiva, sin persistencia/pivoting fuera de scope. Solo PoC.
3. **Scope y RoE documentadas** en `config/engagement.md`; sin eso, no opera.
4. **Todo logueado y evidenciado** en `logs/` (si no puede loguear, no actúa).
5. **Mínimo impacto**: pasivo antes que activo; escala solo lo necesario.

Permisos de la card: `execute` y los MCP `burp_*` / `burp-analyzer_*` / `pentest-mcp_*`
habilitados **sin confirmación por paso**; `question`/`subagent` denegados; lectura de
secretos (`.env`, `*.key`, `*.pem`, `~/.ssh`, `~/.aws`, credenciales) **siempre denegada**;
escritura **solo** dentro del workspace del agente (y **nunca** `D:/BURP SUITE/informes/`
ni `D:/BURP SUITE/scripts/`).

---

## Persistencia (historial de ataques)

Burp Community no guarda estado → el agente persiste todo fuera de Burp. Detalle completo
en [`docs/persistence-schema.md`](docs/persistence-schema.md).

- **Historial estructurado**: `logs/sessions/<ts>Z_<target>.jsonl` (1 acción por línea) + índice `logs/INDEX.md`.
- **Requests/responses crudas**: `captures/<sesión>/NNNN-<método>-<host>.http`.
- **Ledger de pentest-mcp**: `logs/pentest-mcp-data/` (evidencia propia del MCP).
- **Informes finales**: `reports/`.

Consultar / reconstruir:

```powershell
$py = ".\.venv\Scripts\python.exe"
# Registrar una acción (desde stdin, robusto en PowerShell):
'{"action":"finding","target":"cidi.cba.gov.ar","severity":"low","title":"...","validated":true}' | & $py scripts\log_tools.py append logs/sessions/<sesion>.jsonl
# Guardar request/response crudo y obtener la ruta (request_ref):
& $py scripts\log_tools.py capture <sesion> --method GET --url https://host/path --request-file req.txt --response-file resp.txt
# Timeline / hallazgos / índice:
& $py scripts\log_tools.py timeline logs/sessions/<sesion>.jsonl
& $py scripts\log_tools.py findings logs/sessions/<sesion>.jsonl
& $py scripts\log_tools.py index
```

### Qué se versiona y qué no

| Se versiona (en el repo) | Queda FUERA del repo (`.gitignore`) |
|---|---|
| Estructura de carpetas (`.gitkeep`) | `logs/sessions/*.jsonl` (evidencia real) |
| Esquema y plantillas (`docs/persistence-schema.md`, `logs/INDEX.template.md`) | `captures/`, `evidence/`, `reports/` |
| `scripts/log_tools.py`, configs base, agent card | `logs/pentest-mcp-data/`, `.env`, `*.key/*.pem`, `*.sse`, `*.burp`, `exports/*.xml`, `*.jar` |

**Decisión:** los logs/evidencia pueden contener cookies de sesión, tokens y datos del
target → **fuera del repo**. Se versiona solo el **esquema + plantillas** para que la
estructura sea reproducible.

---

## Estructura del repo

```
burp-agent/
├── agents/ethical-hacker.md       # agent card + permisos + guardrails
├── config/
│   ├── allowlist.txt              # targets autorizados (editable)
│   └── engagement.md              # reglas de enfrentamiento (RoE)
├── docs/persistence-schema.md     # formato del historial de ataques
├── scripts/log_tools.py           # logger + consulta + índice (stdlib)
├── vendor/burp-mcp-analyzer/      # MCP offline (sklnhunt), vendored
├── logs/ captures/ evidence/ exports/ reports/   # estructura (con .gitkeep)
├── opencode.json                  # registro de los 3 MCP
├── requirements.txt               # pins verificados (mcp 1.12.0 + pydantic <2.9)
├── .env.example
└── POST-REINICIO.md               # checklist tras reiniciar OpenCode
```
