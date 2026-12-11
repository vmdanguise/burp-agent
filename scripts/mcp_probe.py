import json, subprocess, sys, threading, time

PY = sys.argv[1]
SERVER = sys.argv[2]

p = subprocess.Popen([PY, SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1)

def send(obj):
    p.stdin.write(json.dumps(obj) + "\n"); p.stdin.flush()

send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
    "protocolVersion":"2024-11-05","capabilities":{},
    "clientInfo":{"name":"probe","version":"1.0"}}})

lines = []
def reader():
    for line in p.stdout:
        lines.append(line.strip())
t = threading.Thread(target=reader, daemon=True); t.start()
time.sleep(2.0)
send({"jsonrpc":"2.0","method":"notifications/initialized"})
send({"jsonrpc":"2.0","id":2,"method":"tools/list"})
time.sleep(2.5)
p.terminate()

tools = None
for ln in lines:
    try:
        o = json.loads(ln)
    except Exception:
        continue
    if o.get("id") == 2 and "result" in o:
        tools = [t_["name"] for t_ in o["result"].get("tools", [])]
if tools is not None:
    print("TOOLS_OK", len(tools))
    print(", ".join(tools))
else:
    print("NO_TOOLS_RESPONSE")
    print("RAW:", lines[:3])
    print("STDERR:", p.stderr.read()[:500])
