# Notas de setup de MCP: Burp MCP (puente stdio) y httpx en el PATH

Última actualización: 2026-12-10. Todos los valores salen de pruebas reales en esta máquina (Windows, Node v24.14.0).
Estado: **`burp` conecta en OpenCode y expone 24 tools.** `pentest-mcp` encuentra `httpx`.

---

## 1. Burp MCP

### El problema: SSE legacy contra Streamable HTTP

- El servidor MCP de Burp (`serverInfo: burp-suite 1.1.2`, protocolo `2024-11-05`) escucha en **`127.0.0.1:9876`**. El host y el puerto se configuran en la **pestaña MCP de Burp**.
- Habla **SSE legacy en la raíz `/`**. No tiene Streamable HTTP en `/mcp`:

  | Request | Resultado |
  |---|---|
  | `GET http://127.0.0.1:9876/` | `200` `text/event-stream` (el stream SSE) |
  | `GET /mcp` y `POST /mcp` | `404` |
  | `POST /` sin sessionId | `400` `sessionId query parameter is not provided` |

  El cliente abre el stream con `GET /`. El servidor responde con un evento `endpoint` que trae `?sessionId=<uuid>`, y los JSON-RPC se mandan por POST a `http://127.0.0.1:9876/?sessionId=<uuid>`. El POST devuelve `202` y la respuesta llega por el stream.
- **OpenCode V2 solo usa Streamable HTTP para los MCP `remote`** (<https://opencode.ai/docs/mcp-servers>). El schema no tiene ningún campo para elegir el transporte. `protocol: legacy` cambia la **versión** del protocolo, no el transporte. Por eso **un MCP `remote` apuntado a Burp no conecta**, ni con `/mcp` ni con `/`.

### La solución vigente: MCP local (stdio) con el puente `mcp-remote`

OpenCode lanza `mcp-remote` como un MCP local por stdio. `mcp-remote` habla stdio con OpenCode y SSE legacy con Burp.

Bloque vigente en `opencode.json`:

```json
"burp": {
  "type": "local",
  "command": [
    "npx",
    "-y",
    "mcp-remote@0.18.1",
    "http://127.0.0.1:9876/",
    "--transport",
    "sse-only",
    "--allow-http",
    "--no-oauth",
    "--body-timeout",
    "0"
  ],
  "enabled": true
}
```

| Argumento | Para qué |
|---|---|
| `-y` | npx instala el paquete sin preguntar, porque no hay TTY cuando lo lanza OpenCode. |
| `mcp-remote@0.18.1` | Versión fijada, la que se probó. Así no cambia sola. |
| `http://127.0.0.1:9876/` | Raíz del servidor de Burp, donde vive el SSE. **No va `/mcp`.** |
| `--transport sse-only` | Por defecto `mcp-remote` intenta HTTP primero (`http-first`). Esto lo obliga a usar SSE directamente. |
| `--allow-http` | `mcp-remote` exige HTTPS salvo que se lo permita explícitamente, y Burp sirve en http local. |
| `--no-oauth` | Burp no usa OAuth. Sin este flag, un 401 dispararía un login en el navegador. |
| `--body-timeout 0` | Desactiva el corte por inactividad del stream SSE, que por defecto es de 300 s. Sin esto, el puente se cae si Burp está más de 5 minutos sin enviar nada. |

### Precondiciones

1. **Burp abierto, con *MCP Server Enabled* en `127.0.0.1:9876`, ANTES de arrancar OpenCode.** El puente se conecta al iniciar. Si Burp no está, `burp` queda caído: abrí Burp y reiniciá OpenCode (o reconectá el MCP desde `/mcps`).
2. **Node y npx en el PATH.** Se usó Node v24.14.0.
3. **La primera vez, npx baja `mcp-remote@0.18.1`** a su caché (`%LOCALAPPDATA%\npm-cache\_npx\...`), así que hace falta red hacia npmjs. Las siguientes veces usa el caché.
4. Si cambiás el host o el puerto en la pestaña MCP de Burp, actualizá la URL del `command`.

### Intentos descartados (historia breve)

- `type: remote`, `url: http://127.0.0.1:9876/mcp` daba 404, porque esa ruta no existe en Burp.
- `type: remote`, `url: http://127.0.0.1:9876/` tampoco conectaba, porque OpenCode V2 solo usa Streamable HTTP para remotos y Burp solo habla SSE legacy.

### Si no conecta

- Agregá `"--debug"` al `command` y revisá el log en `~/.mcp-auth/<hash>_debug.log`.
- Probá el puente a mano (ver la sección 4).

---

## 2. httpx (ProjectDiscovery) para pentest-mcp

- `pentest-mcp` busca `httpx-toolkit` o `httpx` en el PATH. Hace falta el **httpx de ProjectDiscovery** (escáner HTTP escrito en Go), **no** el de Python (pip). En esta máquina también hay `httpx.exe` de Python en `Python312\Scripts` y `Python313\Scripts`.
- Binario: **`vendor/bin/httpx.exe`**, release oficial `projectdiscovery/httpx` **v1.13.1**, `windows_amd64` (~53 MB). **Está versionado en el repo.** Su SHA256 comprobado es `fcc86df0f8d72e98c9e14f2c43f8022f947edf08e90885124b1af04add69605e`, el del zip oficial `httpx_1.13.1_windows_amd64.zip`.
- **PATH de usuario, persistente:** hay que poner la carpeta **al principio**, para que gane sobre el httpx de Python. El script no la duplica si ya está:

  ```powershell
  $dir="D:\BURP SUITE\pentest-agent\vendor\bin"   # ajustar si el repo se clona en otra ruta
  $cur=[Environment]::GetEnvironmentVariable("Path","User")
  $parts=$cur -split ';' | ? { $_ -ne '' -and $_.TrimEnd('\') -ne $dir }
  [Environment]::SetEnvironmentVariable("Path", ((@($dir)+$parts) -join ';'), "User")
  ```

  En Windows, el PATH efectivo es *Machine + User*. Ninguna entrada de Machine trae `httpx.exe`, así que alcanza con el orden dentro de User.

---

## 3. Reiniciar OpenCode

Los MCP se lanzan al arrancar y heredan el entorno de ese momento. Después de cambiar el PATH o el bloque `burp`, **cerrá todas las instancias de OpenCode y abrí una nueva**. Si el servicio de fondo sigue con el entorno viejo, corré `opencode service restart`.

---

## 4. Verificación rápida

**Burp en OpenCode:** `opencode mcp list` (o `/mcps`) tiene que mostrar `burp` conectado, y el namespace `burp` tiene que exponer **24 tools**: `send_http1_request`, `send_http2_request`, `create_repeater_tab`, `create_repeater_tab_http2`, `send_to_intruder`, `url_encode`, `url_decode`, `base64_encode`, `base64_decode`, `generate_random_string`, `output_project_options`, `output_user_options`, `set_project_options`, `set_user_options`, `get_proxy_http_history`, `get_proxy_http_history_regex`, `get_organizer_items`, `get_organizer_items_regex`, `get_proxy_websocket_history`, `get_proxy_websocket_history_regex`, `set_task_execution_engine_state`, `set_proxy_intercept_state`, `get_active_editor_contents`, `set_active_editor_contents`.

**Servidor de Burp a mano (solo localhost):**

```powershell
curl.exe -s -o NUL -m 2 -w "%{http_code} %{content_type}`n" http://127.0.0.1:9876/   # 200 text/event-stream (curl corta por timeout: es normal)
curl.exe -s -o NUL -m 3 -w "%{http_code}`n" http://127.0.0.1:9876/mcp                # 404
```

**Puente por stdio, sin OpenCode:** lanzá el `command` y mandale JSON-RPC por stdin, un mensaje por línea:

```powershell
npx -y mcp-remote@0.18.1 http://127.0.0.1:9876/ --transport sse-only --allow-http --no-oauth --body-timeout 0
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"probe","version":"0.1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
```

Resultado obtenido:

```
Connected to remote server using SSEClientTransport
Proxy established successfully between local STDIO and remote SSEClientTransport
initialize -> serverInfo {"name":"burp-suite","version":"1.1.2"}, protocolVersion 2024-11-05
tools/list -> 24 tools
tools/call url_encode("a b&c") -> "a+b%26c"
```

**httpx (en una terminal nueva):**

```powershell
where.exe httpx     # la primera línea tiene que ser ...\pentest-agent\vendor\bin\httpx.exe
httpx -version      # banner projectdiscovery.io + "[INF] Current Version: v1.13.1" (sale con código 1: es normal)
```
