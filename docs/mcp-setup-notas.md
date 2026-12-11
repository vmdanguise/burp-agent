# Notas de setup de MCP: transporte de Burp MCP y httpx en el PATH

Fecha: 2026-12-10. Todos los valores salen de pruebas reales hechas ese día en esta máquina (Windows, usuario `Usuario`).

---

## 1. Burp MCP usa SSE legacy en la raíz `/`, no Streamable HTTP en `/mcp`

### Dónde escucha

- El servidor MCP de Burp escucha en **`127.0.0.1:9876`**.
- El host y el puerto se configuran en la **pestaña MCP de Burp**. Si se cambian ahí, hay que cambiar también `mcp.burp.url` en `opencode.json`.
- Identidad que devuelve el servidor en `initialize`: `serverInfo = {"name": "burp-suite", "version": "1.1.2"}`, `protocolVersion = "2024-11-05"`, `capabilities = {"tools": {"listChanged": false}}`.

### Evidencia (solo contra 127.0.0.1)

| Request | Resultado | Lectura |
|---|---|---|
| `GET http://127.0.0.1:9876/` | `200` `text/event-stream` | El stream SSE vive en la raíz |
| `GET http://127.0.0.1:9876/mcp` | `404` | No hay endpoint `/mcp` |
| `POST http://127.0.0.1:9876/mcp` | `404` | No hay Streamable HTTP en `/mcp` |
| `POST http://127.0.0.1:9876/` (sin sessionId) | `400` `sessionId query parameter is not provided` | Patrón típico de SSE legacy |

### Cómo funciona el handshake (SSE legacy, MCP 2024-11-05)

1. El cliente abre el stream con `GET /` (`Accept: text/event-stream`).
2. El servidor manda por el stream un primer evento `endpoint` con la URL de POST, que es relativa: `data: ?sessionId=<uuid>`. Queda `http://127.0.0.1:9876/?sessionId=<uuid>`.
3. El cliente hace POST de los mensajes JSON-RPC a esa URL. El POST responde `202 Accepted` y **la respuesta real llega por el stream SSE** como evento `message`.

Resultado real de la prueba:

```
GET / -> 200 text/event-stream
first event: endpoint | data: ?sessionId=25e485b6-1a61-4887-ac47-dbefbb82dbd5
POST URL: http://127.0.0.1:9876/?sessionId=25e485b6-1a61-4887-ac47-dbefbb82dbd5
POST initialize -> (202, 'Accepted')
initialize response event: message
 protocolVersion: 2024-11-05
 serverInfo: {'name': 'burp-suite', 'version': '1.1.2'}
 capabilities: {"tools": {"listChanged": false}}
POST notifications/initialized -> (202, 'Accepted')
POST tools/list -> (202, 'Accepted')
tools/list: 24 tools -> ['send_http1_request', 'send_http2_request', 'create_repeater_tab',
  'create_repeater_tab_http2', 'send_to_intruder', 'url_encode', 'url_decode', 'base64_encode',
  'base64_decode', 'generate_random_string', 'output_project_options', 'output_user_options',
  'set_project_options', 'set_user_options', 'get_proxy_http_history', 'get_proxy_http_history_regex',
  'get_organizer_items', 'get_organizer_items_regex', 'get_proxy_websocket_history',
  'get_proxy_websocket_history_regex', 'set_task_execution_engine_state', 'set_proxy_intercept_state',
  'get_active_editor_contents', 'set_active_editor_contents']
```

### Valor de `mcp.burp.url` en `opencode.json`

Antes: `"url": "http://127.0.0.1:9876/mcp"` (daba 404).
Ahora:

```json
"burp": {
  "type": "remote",
  "url": "http://127.0.0.1:9876/",
  "oauth": false,
  "enabled": true
}
```

**Por qué:** el único endpoint MCP que expone Burp es la raíz `/`, tanto para el stream como para los POST con `?sessionId=`. `/mcp` no existe en este servidor.

### PENDIENTE: confirmar que OpenCode habla SSE legacy

- La documentación de OpenCode V2 (<https://opencode.ai/docs/mcp-servers>) describe los MCP `remote` **solo como Streamable HTTP**. El schema (`https://opencode.ai/config.json`) **no trae ningún campo para elegir el transporte**: `McpRemoteConfig` y `Mcp.RemoteConfigEncoded` solo tienen `type`, `url`, `headers`, `oauth`, `enabled`/`disabled`, `timeout`, `protocol`, `pool`, `codemode` e `identity`. El campo `protocol` (`auto`/`legacy`/`2026-07-28`) elige la **versión** del protocolo, no el transporte.
- Por eso no está confirmado que OpenCode conecte con la URL `/`. Puede que el cliente haga un fallback a SSE (como el SDK oficial de MCP) o puede que no.
- **Cómo verificarlo:** reiniciar OpenCode y correr `opencode mcp list` o abrir `/mcps`. Si `burp` aparece `connected`, queda resuelto.
- **Si no conecta:** probar `"protocol": "legacy"` en el bloque `burp`. Si tampoco funciona, poner un puente entre ambos transportes: por ejemplo, un MCP `local` por stdio que hable SSE con Burp (`mcp-remote` / `supergateway` vía `npx`) o el proxy stdio que trae la extensión MCP de Burp.
- Nota: el bloque `burp` sigue usando `enabled` y está directo bajo `mcp`, que es el formato V1. V2 usa `mcp.servers.<nombre>` con `disabled`. El schema todavía acepta el formato V1, así que no se migró: el cambio de hoy se limitó a la URL.

---

## 2. httpx (ProjectDiscovery) en el PATH para pentest-mcp

### Problema

`pentest-mcp` busca `httpx-toolkit` y `httpx` en el PATH. Hace falta el **httpx de ProjectDiscovery** (escáner HTTP escrito en Go), **no** el httpx de Python (cliente HTTP de pip). En esta máquina ya estaba el de Python, y el PATH de usuario lo encontraba primero:

```
C:\Users\Usuario\AppData\Local\Programs\Python\Python312\Scripts\httpx.exe
C:\Users\Usuario\AppData\Local\Programs\Python\Python313\Scripts\httpx.exe
```

### Instalación (binario oficial del release; no hay Go ni scoop en esta máquina)

- Release: `projectdiscovery/httpx` **v1.13.1**, asset `httpx_1.13.1_windows_amd64.zip`.
- SHA256 comprobado contra `httpx_1.13.1_checksums.txt`: `fcc86df0f8d72e98c9e14f2c43f8022f947edf08e90885124b1af04add69605e` (coincide).
- Binario: **`D:\BURP SUITE\pentest-agent\vendor\bin\httpx.exe`** (~53 MB). **No se versiona** (es un binario grande); queda sin trackear en git.

### PATH de usuario (persistente)

Se agregó `D:\BURP SUITE\pentest-agent\vendor\bin` **al principio** del PATH del usuario, para que gane sobre los `httpx.exe` de Python, y se evitó duplicarlo:

```powershell
$dir="D:\BURP SUITE\pentest-agent\vendor\bin"
$cur=[Environment]::GetEnvironmentVariable("Path","User")
$parts=$cur -split ';' | ? { $_ -ne '' -and $_.TrimEnd('\') -ne $dir }
[Environment]::SetEnvironmentVariable("Path", ((@($dir)+$parts) -join ';'), "User")
```

Ojo: en Windows el PATH efectivo es *Machine + User*. Ninguna entrada de Machine tiene `httpx.exe`, así que el orden dentro de User alcanza.

### Resultado de la verificación (proceso nuevo con el PATH Machine+User)

```
where.exe httpx
D:\BURP SUITE\pentest-agent\vendor\bin\httpx.exe      <- primero: ProjectDiscovery
C:\Users\Usuario\AppData\Local\Programs\Python\Python312\Scripts\httpx.exe
C:\Users\Usuario\AppData\Local\Programs\Python\Python313\Scripts\httpx.exe

httpx -version
    __    __  __       _  __
   / /_  / /_/ /_____ | |/ /
  / __ \/ __/ __/ __ \|   /
 / / / / /_/ /_/ /_/ /   |
/_/ /_/\__/\__/ .___/_/|_|
             /_/
		projectdiscovery.io
[INF] Current Version: v1.13.1
```

(`httpx -version` escribe en stderr y sale con código 1. Es normal en ProjectDiscovery y no indica un error.)

---

## 3. Hay que REINICIAR OpenCode

- **PATH:** los procesos heredan el entorno del padre. `pentest-mcp` lo lanza OpenCode, así que solo va a ver el nuevo PATH si OpenCode (y su servicio de fondo) se inicia **después** del cambio. Hay que cerrar todas las ventanas o terminales de OpenCode y abrir una nueva. Si sigue sin verlo, correr `opencode service restart`.
- **opencode.json:** los MCP se levantan al arranque, así que hay que reiniciar para que `burp` use la URL nueva. (La documentación de V2 dice que la config se recarga en caliente, pero reiniciar no hace daño y es necesario igual por el PATH.)

---

## 4. Cómo verificar

### Burp MCP (handshake SSE, solo 127.0.0.1)

Rápido con curl:

```powershell
curl.exe -s -o NUL -m 2 -w "GET / -> %{http_code} %{content_type}`n" http://127.0.0.1:9876/      # 200 text/event-stream (curl corta por timeout: es normal)
curl.exe -s -o NUL -m 3 -w "GET /mcp -> %{http_code}`n" http://127.0.0.1:9876/mcp              # 404
curl.exe -s -m 3 -X POST -H "Content-Type: application/json" -d "{}" http://127.0.0.1:9876/    # 400 sessionId query parameter is not provided
```

Handshake completo con Python del `.venv` (abre el stream, lee el evento `endpoint`, manda `initialize` + `tools/list` y lee las respuestas por el stream):

```python
import json, threading, queue, urllib.request, urllib.parse
BASE = "http://127.0.0.1:9876/"
events = queue.Queue()
def reader(resp):
    ev, data = None, []
    for raw in resp:
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        if line == "":
            if data: events.put((ev or "message", "\n".join(data)))
            ev, data = None, []
        elif line.startswith("event:"): ev = line[6:].strip()
        elif line.startswith("data:"): data.append(line[5:].lstrip())
resp = urllib.request.urlopen(urllib.request.Request(BASE, headers={"Accept": "text/event-stream"}), timeout=15)
threading.Thread(target=reader, args=(resp,), daemon=True).start()
ev, data = events.get(timeout=10)                 # ("endpoint", "?sessionId=...")
post_url = urllib.parse.urljoin(BASE, data)
def post(o):
    r = urllib.request.Request(post_url, data=json.dumps(o).encode(),
                               headers={"Content-Type": "application/json"}, method="POST")
    return urllib.request.urlopen(r, timeout=10).status          # 202
post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05",
      "capabilities": {}, "clientInfo": {"name": "sse-probe", "version": "0.1"}}})
print(json.loads(events.get(timeout=10)[1])["result"]["serverInfo"])   # {'name': 'burp-suite', ...}
post({"jsonrpc": "2.0", "method": "notifications/initialized"})
post({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
print(len(json.loads(events.get(timeout=10)[1])["result"]["tools"]))   # 24
```

Después de reiniciar OpenCode: `opencode mcp list`. Se espera ver `burp` como `connected` (es el punto pendiente de la sección 1).

### httpx

En una terminal **nueva**:

```powershell
where.exe httpx     # la primera línea tiene que ser D:\BURP SUITE\pentest-agent\vendor\bin\httpx.exe
httpx -version      # [INF] Current Version: v1.13.1 + banner projectdiscovery.io
```
