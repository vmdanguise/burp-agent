import json, subprocess, sys, threading, time

# argv: shell command string to launch the MCP server over stdio
CMD = sys.argv[1:]

p = subprocess.Popen(CMD, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE, text=True, encoding="utf-8",
                     bufsize=1, shell=False)

def send(obj):
    p.stdin.write(json.dumps(obj) + "\n"); p.stdin.flush()

lines = []
def reader():
    for line in p.stdout:
        lines.append(line.strip())
threading.Thread(target=reader, daemon=True).start()

try:
    send({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
        "protocolVersion":"2024-11-05","capabilities":{},
        "clientInfo":{"name":"probe","version":"1.0"}}})
    time.sleep(8.0)
    send({"jsonrpc":"2.0","method":"notifications/initialized"})
    send({"jsonrpc":"2.0","id":2,"method":"tools/list"})
    time.sleep(5.0)
finally:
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
    print("RAW_FIRST3:", lines[:3])
    try:
        print("STDERR:", p.stderr.read()[:800])
    except Exception as e:
        print("stderr read err", e)
