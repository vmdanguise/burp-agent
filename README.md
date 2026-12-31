# pentest-agent — Agente de Hacking Ético con Burp + OpenCode

Stack reproducible para conducir un **pentest web responsable** desde OpenCode,
manejando **Burp Suite** vía MCP, con un agente "hacker ético" que opera de forma
autónoma en los pasos técnicos pero **solo dentro de un scope autorizado por escrito**.

Como **Burp Suite Community no persiste** proyectos ni proxy history, este repo incluye
una **capa de persistencia propia**: el agente guarda a disco cada acción, request/response
y hallazgo (ver [Persistencia](#persistencia)).

> ⚖️ **Legal, no negociable.** Usar **solo** contra sistemas con **autorización escrita
> previa** del dueño. El acceso no autorizado a sistemas informáticos es ilegal.

---

## Autoría y créditos

**Autor:** el agente `ethical-hacker`, la capa de persistencia, los scripts y la
integración/compilación de todo el stack fueron hechos por **Vicente Matías Danguise**.

Este proyecto se apoya en trabajo de terceros:

| Proyecto | Autor | Uso en este repo | Licencia |
|---|---|---|---|
| [Burp Suite Community Edition](https://portswigger.net/burp/communitydownload) | PortSwigger | Proxy, Repeater e Intruder que maneja el agente | Gratuita (términos de PortSwigger) |
| [MCP Server para Burp](https://github.com/PortSwigger/mcp-server) (`burp-mcp-all.jar`) | PortSwigger | Extensión que expone Burp por MCP | GPL-3.0 |
| [Strix](https://github.com/usestrix/strix) | usestrix | Skills de pentest (`strix-skills/`) que guían la metodología del agente | Apache-2.0 |
| [burp-mcp-analyzer](https://github.com/sklnhunt/burp-mcp-analyzer) | sklnhunt | MCP offline en `vendor/burp-mcp-analyzer/` | Sin licencia declarada |
| [pentest-mcp](https://github.com/DMontgomery40/pentest-mcp) | DMontgomery40 | MCP de assessment con scope-gate | AGPL-3.0 |
| [nuclei](https://github.com/projectdiscovery/nuclei), [httpx](https://github.com/projectdiscovery/httpx), [subfinder](https://github.com/projectdiscovery/subfinder) | ProjectDiscovery | Binarios de recon y escaneo | MIT |
| [ffuf](https://github.com/ffuf/ffuf) / [gobuster](https://github.com/OJ/gobuster) | ffuf / OJ Reeves | Fuzzing de contenido | MIT / Apache-2.0 |
| [ARTEX](https://github.com/BaaRai/ARTEX) (BaaRai) | BaaRai / Autumn-27 | Knowledge taxonomy, homoglyph generator, intercept rules, wire, OOB | AGPL-3.0 |
| [ARTEX](https://github.com/RuoJi6/ARTEX) (RuoJi6) | RuoJi6 / Autumn-27 | Intelligence module, prohibited targets guard, confined FS | AGPL-3.0 |
| [ARTEX](https://github.com/failsafe-security/artex) (failsafe) | failsafe-security | OAST, replay/identity diff, audited supply chain | AGPL-3.0 |

Gracias a PortSwigger por **Burp Suite Community**, al equipo de **Strix** por publicar
sus skills de forma abierta, y a los mantenedores de **ARTEX** (BaaRai, RuoJi6,
failsafe-security) por las herramientas de pentest autónomo.

---

## ¿Qué es esto?

Un agente de pentest web responsable que corre en **OpenCode**, con **3 MCPs** activos:

| MCP | Rol | Transporte |
|---|---|---|
| `burp` | Driver de Burp Suite vivo (proxy, Repeater, Intruder, Collaborator, scanner) | stdio (puente `mcp-remote` → SSE legacy) |
| `burp-analyzer` | Análisis offline de exports XML de Burp (19 tools: endpoints, secrets, headers, vulns, reportes) | stdio (Python local) |
| `pentest-mcp` | Assessment con scope-gate (nmap, httpx, nuclei, ffuf, gobuster, subfinder, nikto) | stdio (npx) |

Incluye el agente especializado [`agents/ethical-hacker.md`](agents/ethical-hacker.md) con
guardrails éticos, capa de persistencia en `logs/sessions/`, `captures/`, `evidence/`,
`reports/`, y toolchain de binarios en `vendor/bin/`.

---

## Prerequisitos

- **Windows** con PowerShell (hay Git Bash para los `.sh`).
- **OpenCode** instalado y ejecutado **dentro de este directorio**.
- **Burp Suite** (Community o Pro) con la extensión **"MCP Server"** instalada desde el
  BApp Store (`burp-mcp-all.jar`) — ver paso 2.
- **Java 17+** (para Burp / la extensión). Verificado: `java 17.0.15`.
- **Node.js v18+** y `npx` (para `mcp-remote` y `pentest-mcp`). Verificado: Node v24.
- **Python 3.10+** con `venv` (para `burp-analyzer`). Verificado: Python 3.12.
- **Git**.

---

## Instalación rápida

### 1. Clonar e instalar dependencias

```powershell
git clone <repo-url>
cd pentest-agent

# Crea el .venv, descarga los binarios de vendor/bin (SHA256 verificado),
# instala nmap con winget y agrega vendor/bin al inicio del PATH de usuario
powershell -ExecutionPolicy Bypass -File .\install.ps1

# burp-mcp-analyzer ya viene vendored en vendor/burp-mcp-analyzer/
# Si faltara, clonarlo manualmente:
# git clone https://github.com/sklnhunt/burp-mcp-analyzer.git vendor/burp-mcp-analyzer

# pentest-mcp no requiere instalación previa: npx lo baja on-demand
npm view pentest-mcp version   # confirmar que resuelve

# Config local (si se necesita)
copy .env.example .env
```

> ⚠️ Las rutas en `opencode.json` están absolutas a `D:/BURP-SUITE/pentest-agent`.
> Si clonás en otra ruta, ajustá las rutas en `opencode.json` (bloque `burp-analyzer` y
> variable `PENTEST_DATA_DIR` de `pentest-mcp`).

---

### 2. Configurar Burp Suite

1. Abrir **Burp Suite**.
2. `Extensions → Installed`: confirmar que **"MCP Server"** está cargado. Si no:
   `Add → Java → seleccionar burp-mcp-all.jar`.
3. Pestaña **`MCP`**: tildar **`Enabled`**. Puerto `9876`, host `127.0.0.1`.
4. En **Auto-Approved HTTP Targets**: agregar los dominios del engagement
   (p. ej. `cidi.cba.gov.ar`) para que el agente no quede bloqueado en el diálogo de
   aprobación de Burp en cada request.

> **IMPORTANTE:** Burp debe estar abierto y el MCP activo **ANTES** de arrancar OpenCode.
> El puente se conecta al iniciar. Si arrancás OpenCode sin Burp, el MCP `burp` queda
> desconectado — abrí Burp y luego reconectá desde `/mcps` en la TUI.

---

### 3. Toolchain de binarios (vendor/bin/)

Todos los binarios de pentest van en `vendor/bin/`. Esa carpeta debe estar al **inicio**
del PATH de usuario para que el `httpx` de ProjectDiscovery gane sobre los `httpx.exe`
de Python que pueden estar en `Python312\Scripts` o `Python313\Scripts`.

`install.ps1` hace esto solo. Después de correrlo, **reiniciar la terminal** (o cerrar y
reabrir OpenCode) para que el PATH se aplique.

Los binarios **no se versionan** (`vendor/bin/*.exe` en `.gitignore`). `install.ps1` los
descarga de los releases oficiales y verifica cada zip contra el `checksums.txt` publicado:

| Binario | Versión | Fuente |
|---|---|---|
| `nuclei.exe` | v3.11.1 | [projectdiscovery/nuclei](https://github.com/projectdiscovery/nuclei/releases) |
| `httpx.exe` | v1.13.1 | [projectdiscovery/httpx](https://github.com/projectdiscovery/httpx/releases) |
| `subfinder.exe` | v2.17.0 | [projectdiscovery/subfinder](https://github.com/projectdiscovery/subfinder/releases) |
| `ffuf.exe` | v2.3.0 | [ffuf/ffuf](https://github.com/ffuf/ffuf/releases) |
| `gobuster.exe` | v3.8.2 | [OJ/gobuster](https://github.com/OJ/gobuster/releases) |
| `nmap` | última | `winget install Insecure.Nmap` (queda en el PATH del sistema) |
| `nikto` (opcional, manual) | — | [sullo/nikto](https://github.com/sullo/nikto), requiere `winget install StrawberryPerl.StrawberryPerl` |

Opciones: `-SkipVenv`, `-SkipBinaries`, `-SkipPath`, `-Force` (vuelve a descargar todo).

> **Windows Defender** puede bloquear `httpx` u otras herramientas de pentest como
> "software potencialmente no deseado". Si `install.ps1` avisa que falló por eso, revisá
> **Seguridad de Windows → Historial de protección**, permití el archivo si confiás en el
> release oficial y volvé a correr el script.

---

### 4. Abrir OpenCode

Abrir OpenCode **dentro de este directorio**. Los MCPs se cargan automáticamente desde
`opencode.json`:

```powershell
cd "D:\BURP-SUITE\pentest-agent"
opencode
```

Verificar que los 3 MCPs están conectados: **`/mcps`** en la TUI debe mostrar `burp`,
`burp-analyzer` y `pentest-mcp` como `connected`.

---

## Estructura del proyecto

```
pentest-agent/
├── agents/
│   └── ethical-hacker.md        # Agent card: permisos, guardrails éticos, instrucciones
├── captures/                    # Requests/responses crudas (excluido del repo)
│   └── .gitkeep
├── config/
│   ├── allowlist.txt            # Targets autorizados (editar antes de cada engagement)
│   └── engagement.md            # Reglas de enfrentamiento (RoE) del engagement activo
├── docs/
│   ├── mcp-setup-notas.md       # Notas técnicas del setup (SSE, PATH, verificación)
│   └── persistence-schema.md    # Formato JSONL del historial de ataques
├── evidence/                    # Evidencia adicional (excluido del repo)
│   └── .gitkeep
├── exports/                     # Exports XML de Burp (excluido del repo)
│   └── .gitkeep
├── logs/
│   ├── sessions/                # Historial estructurado por sesión .jsonl (excluido)
│   │   └── .gitkeep
│   ├── pentest-mcp-data/        # Ledger interno de pentest-mcp (excluido)
│   │   └── .gitkeep
│   └── INDEX.template.md        # Plantilla del índice de sesiones
├── reports/                     # Informes finales (excluido del repo)
│   └── .gitkeep
├── scripts/
│   ├── log_tools.py             # Logger JSONL: append / capture / timeline / findings / index
│   ├── mcp_probe.py             # Probe de conectividad MCP
│   └── mcp_probe_cmd.py         # Variante por comando
├── vendor/
│   ├── artex/                   # 3 repos ARTEX complementarios (no versionados; los clona install-artex.ps1)
│   │   ├── BaaRai/              # Principal: 23 skills, sandbox, egress-guard, wire, oob, knowledge
│   │   ├── RuoJi6/              # Dev original: intelligence, confined FS, prohibited targets guard
│   │   └── failsafe/            # Fork auditado: OAST, replay/identity diff, supply-chain hardened
│   ├── bin/                     # Binarios de pentest (no versionados; los baja install.ps1)
│   └── burp-mcp-analyzer/       # MCP offline vendored (sklnhunt/burp-mcp-analyzer)
├── .env.example                 # Plantilla de variables de entorno (sin secretos)
├── .gitignore
├── install.ps1                  # Instalador: .venv + binarios + PATH
├── install-artex.ps1            # Clona los 3 repos ARTEX en vendor/artex/
├── opencode.json                # Registro de los 3 MCPs + permisos de lectura
├── POST-REINICIO.md             # Checklist tras reiniciar OpenCode
└── requirements.txt             # Pins Python verificados (mcp 1.12.0, pydantic <2.9)
```

---

## MCPs configurados (opencode.json)

| MCP | Rol | Transporte | Nota clave |
|---|---|---|---|
| `burp` | Driver de Burp Suite vivo: 24 tools (proxy history, Repeater, Intruder, encoding, scanner…) | `local` stdio → `npx mcp-remote@0.18.1` → SSE legacy en `http://127.0.0.1:9876/` | Burp habla SSE legacy en `/`, NO Streamable HTTP en `/mcp`. OpenCode V2 solo soporta Streamable HTTP para MCPs remotos → solución: puente stdio con `mcp-remote`. Ver sección [Notas técnicas](#notas-técnicas-importantes). |
| `burp-analyzer` | Análisis offline de exports XML: endpoints, params, secrets, headers, vulns, curl, reportes | `local` stdio → `.venv/Scripts/python.exe vendor/burp-mcp-analyzer/burp_mcp_server.py` | Ruta absoluta al venv y al script. Si clonás en otra ruta, actualizar `opencode.json`. |
| `pentest-mcp` | Recon y assessment: nmap, httpx, nuclei, ffuf, gobuster, subfinder, nikto, wordlists, ledger | `local` stdio → `npx -y pentest-mcp@0.9.0` | Requiere los binarios en el PATH. Variable `PENTEST_DATA_DIR` apunta a `logs/pentest-mcp-data/`. |

---

## Allowlist y RoE

Antes de cualquier engagement:

1. **Editar `config/allowlist.txt`**: un dominio/IP por línea, solo targets con
   autorización escrita.
2. **Completar `config/engagement.md`**: nombre del cliente, fecha, ventana horaria,
   scope, exclusiones, contacto de emergencia.

El agente `ethical-hacker` no opera si estos archivos no están completos o si el target
no está en la allowlist.

---

## Flujo de un engagement

1. **Autorización y scope** — completar `config/engagement.md` + `config/allowlist.txt`.
2. **Levantar Burp** con MCP Server habilitado (puerto 9876, targets en Auto-Approved).
3. **Abrir OpenCode** en este directorio. Verificar `/mcps` → 3 conectados.
4. **Registrar engagement** con `pentest-mcp.createEngagement` (activa el scope-gate del MCP).
5. **Recon pasivo** — proxy history de Burp, `httpxProbe`, `subfinderEnum`.
6. **Mapeo** — site map, superficie de ataque; capturas crudas a `captures/`.
7. **Pruebas activas acotadas** — PoC no destructivos vía `burp.send_http1_request` y
   sondas de `pentest-mcp` (`nucleiScan`, `ffufScan`, `nikto`…).
8. **Validación manual** — confirmar cada hallazgo antes de reportar.
9. **Informe** — export XML → `burp-analyzer.generate_report`; informe a `reports/`.
10. **Cierre** — `pentest-mcp.closeEngagement`, `session_end` en el log, `log_tools.py index`.

Cada acción queda en `logs/sessions/<ts>Z_<target>.jsonl`. Los requests/responses crudos
van a `captures/`. Ver [`docs/persistence-schema.md`](docs/persistence-schema.md).

---

## Guardrails éticos

Definidos en [`agents/ethical-hacker.md`](agents/ethical-hacker.md):

1. **Allowlist obligatoria** — solo opera contra targets en `config/allowlist.txt` con
   autorización escrita previa.
2. **Sin daño** — prohibido DoS, borrar/modificar/exfiltrar datos, fuerza bruta agresiva,
   persistencia o pivoting fuera de scope. Solo PoC.
3. **RoE documentadas** — `config/engagement.md` debe existir y estar completo.
4. **Logging obligatorio** — si no puede loguear, no actúa.
5. **Mínimo impacto** — pasivo antes que activo; escala solo lo necesario.

Permisos de la card: tools `burp_*`, `burp-analyzer_*`, `pentest-mcp_*` y `execute`
habilitados sin confirmación por paso. Lectura de secretos (`.env`, `*.key`, `*.pem`,
`~/.ssh`, `~/.aws`) **siempre denegada**. Escritura solo dentro del workspace.

---

## Persistencia

Ver detalle completo en [`docs/persistence-schema.md`](docs/persistence-schema.md).

```
logs/sessions/<ts>Z_<target>.jsonl   # 1 acción por línea (session_start, http_request, finding…)
logs/INDEX.md                        # índice de sesiones (generado por log_tools.py)
captures/<sesion>/NNNN-<método>-<host>.http   # requests/responses crudas
logs/pentest-mcp-data/               # ledger interno de pentest-mcp
reports/                             # informes finales
```

Usar `scripts/log_tools.py`:

```powershell
$py = ".\.venv\Scripts\python.exe"

# Registrar una acción:
'{"action":"finding","target":"example.com","severity":"low","title":"...","validated":true}' |
  & $py scripts\log_tools.py append logs/sessions/<sesion>.jsonl

# Capturar request/response crudo:
& $py scripts\log_tools.py capture <sesion> --method GET --url https://host/path `
  --request-file req.txt --response-file resp.txt

# Timeline / hallazgos / índice:
& $py scripts\log_tools.py timeline logs/sessions/<sesion>.jsonl
& $py scripts\log_tools.py findings logs/sessions/<sesion>.jsonl
& $py scripts\log_tools.py index
```

---

## Notas técnicas importantes

### SSE legacy de Burp MCP (causa raíz del puente stdio)

Burp MCP (`burp-suite 1.1.2`, protocolo `2024-11-05`) habla **SSE legacy en la raíz `/`**,
no Streamable HTTP en `/mcp`:

| Request | Resultado |
|---|---|
| `GET http://127.0.0.1:9876/` | `200 text/event-stream` (stream SSE) |
| `GET /mcp` o `POST /mcp` | `404` |

OpenCode V2 solo usa Streamable HTTP para MCPs de tipo `remote`. Por eso **un MCP remoto
apuntando a Burp no conecta**. La solución es un puente stdio:

```
OpenCode ←stdio→ npx mcp-remote@0.18.1 ←SSE legacy→ Burp :9876/
```

Flags clave de `mcp-remote`:
- `--transport sse-only` → fuerza SSE directo (sin intentar HTTP primero)
- `--allow-http` → permite URL `http://` (Burp no tiene TLS local)
- `--no-oauth` → evita flujo OAuth si Burp devuelve un 401
- `--body-timeout 0` → desactiva corte por inactividad del stream (default 300 s)

Ver [`docs/mcp-setup-notas.md`](docs/mcp-setup-notas.md) para historia completa y
verificación del puente por stdio.

### httpx — evitar colisión de PATH

`pentest-mcp` busca `httpx` o `httpx-toolkit` en el PATH. En Windows puede haber dos
`httpx.exe` de Python (`Python312\Scripts\`, `Python313\Scripts\`) que se pisan con el
de ProjectDiscovery.

**Solución:** `vendor/bin/` va al **inicio** del PATH de usuario (ver
[paso 3 de instalación](#3-toolchain-de-binarios-vendorbin)).

Verificar:
```powershell
where.exe httpx      # la primera línea debe ser ...\pentest-agent\vendor\bin\httpx.exe
httpx -version       # "Current Version: v1.13.1" (sale con código 1: es normal)
```

### Verificación de Burp MCP

```powershell
# El stream SSE responde 200:
curl.exe -s -o NUL -m 2 -w "%{http_code} %{content_type}`n" http://127.0.0.1:9876/

# /mcp no existe (404):
curl.exe -s -o NUL -m 3 -w "%{http_code}`n" http://127.0.0.1:9876/mcp

# En la TUI de OpenCode: /mcps → burp debe mostrar 24 tools
```

---

## Qué se versiona y qué no

| ✅ Versionado | ❌ Fuera del repo (`.gitignore`) |
|---|---|
| `agents/ethical-hacker.md` | `logs/sessions/*.jsonl` (evidencia real) |
| `scripts/` (log_tools, mcp_probe, phishing_recon) | `captures/`, `evidence/`, `reports/` |
| `docs/` (mcp-setup-notas, persistence-schema) | `logs/pentest-mcp-data/` |
| `config/allowlist.txt`, `config/engagement.md` | `.env`, `*.key`, `*.pem` |
| `vendor/burp-mcp-analyzer/` (MCP vendored) | `*.jar`, `*.burp`, `*.sse` |
| `install.ps1` (reinstala venv y binarios) | `vendor/bin/*.exe` (los descarga `install.ps1`) |
| `install-artex.ps1` (clona repos ARTEX) | `vendor/artex/` (repos terceros; los clona `install-artex.ps1`) |
| `opencode.json`, `requirements.txt`, `.env.example`, `.gitignore` | `.venv/`, `node_modules/`, `__pycache__/` |

**Por qué los logs quedan fuera:** pueden contener cookies de sesión, tokens y datos
reales del target. Se versiona solo el **esquema + plantillas** para que la estructura
sea reproducible al clonar.

---

## Checklist rápida post-reinicio

Ver [`POST-REINICIO.md`](POST-REINICIO.md) para el checklist completo.

1. ✅ Burp abierto con MCP Server habilitado en `127.0.0.1:9876`
2. ✅ Targets del engagement en Auto-Approved HTTP Targets de Burp
3. ✅ OpenCode abierto en `D:\BURP-SUITE\pentest-agent`
4. ✅ `/mcps` → `burp`, `burp-analyzer`, `pentest-mcp` conectados
5. ✅ `config/allowlist.txt` y `config/engagement.md` actualizados
