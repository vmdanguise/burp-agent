# POST-REINICIO — Checklist para activar y usar los MCP

Este doc es el handoff para **después de reiniciar OpenCode**. Los MCP de
`opencode.json` (`burp`, `burp-analyzer`, `pentest-mcp`) se cargan **al iniciar OpenCode
dentro de `D:\BURP SUITE\pentest-agent`**. No iniciar ningún pentest hasta terminar el
checklist.

---

## 0) Estado al momento del handoff

- ✅ Capa de persistencia terminada y **probada** (`scripts/log_tools.py`: append/capture/timeline/findings/index OK).
- ✅ `burp-analyzer` **probado en vivo** por stdio (19 tools) con venv `.venv` (mcp 1.12.0 + pydantic 2.8.2).
- ✅ `pentest-mcp@0.9.0` **probado en vivo** por stdio vía `npx` (19 tools).
- ⏳ `burp` (MCP remoto PortSwigger) **configurado, no probado en vivo** desde OpenCode (depende de Burp abierto + `/mcp` habilitado).
- Push del repo: ver reporte final del agente / sección 6.

---

## 1) Abrir OpenCode/Orca en el working dir correcto

```powershell
cd "D:\BURP SUITE\pentest-agent"
opencode
```

- **Orca:** crear/entrar a un worktree o contexto cuya working dir sea
  `D:\BURP SUITE\pentest-agent` y spawnear ahí el agente, para que herede este `opencode.json`.
- Importante: si abrís OpenCode en `D:\BURP SUITE` (la carpeta padre) NO toma este
  `opencode.json`. Tiene que ser **dentro de `pentest-agent`**.

---

## 2) Precondiciones de Burp (hacerlas ANTES del punto 3)

1. **Burp Suite abierto.**
2. `Extensions → Installed`: **"MCP Server"** cargado (si no: Add → Java → `D:/BURP SUITE/burp-mcp-all.jar`).
3. Pestaña **`MCP`**: **`Enabled`** tildado. Escuchando en `127.0.0.1:9876`.
4. **Auto-Approved HTTP Targets**: agregar `cidi.cba.gov.ar` (así el agente no se bloquea
   en el diálogo de aprobación de Burp en cada request).

---

## 3) Verificar que cada MCP levantó

En la TUI de OpenCode: comando **`/mcps`**. Deberían figurar los 3 conectados.

### 3a) `burp` (remoto PortSwigger)
- Debe aparecer **connected**. Si falla:
  - `Connection refused` → Burp no está abierto / extensión no cargada / `Enabled` sin tildar.
  - `HTTP 400 sessionId ...` → la URL quedó sin `/mcp` (debe ser `http://127.0.0.1:9876/mcp`).
  - `403 Forbidden` → request no vino de localhost o parece browser.
- Prueba manual rápida (PowerShell) de que el puerto responde:
  ```powershell
  Test-NetConnection 127.0.0.1 -Port 9876
  ```

### 3b) `burp-analyzer` (python local) — ya probado, re-verificable
```powershell
cd "D:\BURP SUITE\pentest-agent"
$py = (Resolve-Path ".\.venv\Scripts\python.exe").Path
& $py ".\scripts\mcp_probe.py" $py ".\vendor\burp-mcp-analyzer\burp_mcp_server.py"
# Esperado: "TOOLS_OK 19" + lista de tools
```
Si falla por el SDK (`'Server' object has no attribute 'list_tools'`): el venv quedó con
`mcp` 2.x. Reinstalar los pins:
```powershell
& $py -m pip install -r requirements.txt
& $py -m pip uninstall -y mcp-types   # si quedó colgado por conflicto
```

### 3c) `pentest-mcp` (npx) — ya probado, re-verificable
```powershell
npm view pentest-mcp@0.9.0 version      # confirma que el paquete existe/baja
```
**Si `pentest-mcp@0.9.0` no existe / no baja:**
- Usar la última: en `opencode.json` cambiar `"pentest-mcp@0.9.0"` por `"pentest-mcp@latest"`
  (o fijar otra versión que liste `npm view pentest-mcp versions`).
- Fuente alternativa (clonar y correr desde source):
  ```powershell
  git clone https://github.com/DMontgomery40/pentest-mcp.git vendor/pentest-mcp
  cd vendor/pentest-mcp; npm install; npm run build
  ```
  y apuntar el comando del MCP al binario/entry resultante.
- La primera invocación por `npx` puede tardar (descarga). Es normal.

---

## 4) Invocar al agente ético y generar informe ENRIQUECIDO sobre CiDi

Target: `https://cidi.cba.gov.ar/portal-publico/`. Reutilizar la evidencia que ya dejó la
otra sesión de recon en **`D:\BURP SUITE\informes\evidencia-cidi-2026-12-10\`**
(esa carpeta es **solo lectura** para este agente — NO escribir ahí).

Prompt sugerido al subagente `ethical-hacker`:

```
Pentest responsable de https://cidi.cba.gov.ar/portal-publico/.
1. Confirmá que cidi.cba.gov.ar está en config/allowlist.txt y leé config/engagement.md.
2. Registrá el engagement en pentest-mcp (createEngagement) con la allowlist y la ventana.
3. Abrí una sesión de log en logs/sessions/.
4. LEÉ (solo lectura) la evidencia previa en D:\BURP SUITE\informes\evidencia-cidi-2026-12-10\
   y usala como punto de partida.
5. Enriquecé: recon pasivo + mapeo + PoC no destructivos vía los MCP burp / pentest-mcp,
   logueando cada acción y guardando capturas crudas en captures/.
6. Validá cada hallazgo y generá el informe ENRIQUECIDO en reports/ (markdown),
   combinando la evidencia previa con los nuevos hallazgos.
7. Cerrá el engagement y corré log_tools.py index.
```

> El agente se detiene solo si el target no está autorizado o faltan las RoE. No hace
> falta aprobar cada paso técnico.

### Reutilizar la evidencia previa con burp-analyzer
Si en `informes\evidencia-cidi-2026-12-10\` hay un export XML de Burp:
```
burp-analyzer.load_burp_file  -> ruta del XML
burp-analyzer.generate_report / get_vulnerabilities / find_sensitive_data ...
```
Combinar esa salida con los nuevos hallazgos en el informe de `reports/`.

---

## 5) Dónde quedan los logs / historial de ataques

- **Historial estructurado**: `logs/sessions/<ts>Z_<target>.jsonl` (1 acción por línea).
- **Índice legible**: `logs/INDEX.md` (regenerar con `log_tools.py index`).
- **Requests/responses crudas**: `captures/<sesión>/NNNN-<método>-<host>.http`.
- **Ledger propio de pentest-mcp**: `logs/pentest-mcp-data/`.
- **Informes finales**: `reports/`.

Todo esto está **fuera del repo** (`.gitignore`) por ser evidencia sensible; se versiona
solo el esquema + plantillas. Ver `docs/persistence-schema.md`.

---

## 6) Pendientes tras el reinicio

- [ ] Confirmar `burp` **connected** en `/mcps` (único no probado en vivo; requiere Burp abierto).
- [ ] Confirmar `burp-analyzer` y `pentest-mcp` connected en `/mcps` (ya probados por stdio fuera de OpenCode).
- [ ] Agregar `cidi.cba.gov.ar` a Auto-Approved HTTP Targets en Burp.
- [ ] Completar la referencia de autorización en `config/engagement.md`.
- [ ] Recién entonces: ejecutar el pentest y generar el informe enriquecido.
