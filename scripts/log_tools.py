#!/usr/bin/env python3
"""
log_tools.py - Capa de persistencia del historial de ataques del ethical-hacker.

Burp Community no guarda estado: esta herramienta persiste cada accion a disco en
JSONL + un indice Markdown, y guarda requests/responses crudas como .http.

Uso:
  # Registrar una accion (lee el JSON del objeto por --data o stdin)
  python log_tools.py append <session.jsonl> --data '{"action":"finding", ...}'

  # Guardar un request/response crudo y devolver la ruta (para request_ref)
  python log_tools.py capture <session_name> --method GET --url https://host/path \
      --request-file req.txt --response-file resp.txt

  # Consultas
  python log_tools.py timeline <session.jsonl>
  python log_tools.py findings <session.jsonl>
  python log_tools.py index            # regenera logs/INDEX.md

Diseno: 100% stdlib, sin dependencias. Rutas relativas a la raiz del proyecto.
"""
import argparse
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SESSIONS_DIR = ROOT / "logs" / "sessions"
CAPTURES_DIR = ROOT / "captures"
INDEX_PATH = ROOT / "logs" / "INDEX.md"


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _next_seq(session_file: pathlib.Path) -> int:
    if not session_file.exists():
        return 1
    n = 0
    with session_file.open("r", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                n += 1
    return n + 1


def cmd_append(args) -> int:
    session_file = pathlib.Path(args.session)
    if not session_file.is_absolute():
        session_file = ROOT / session_file
    session_file.parent.mkdir(parents=True, exist_ok=True)

    raw = args.data if args.data else sys.stdin.read()
    obj = json.loads(raw)

    obj.setdefault("ts", _now())
    obj.setdefault("seq", _next_seq(session_file))
    obj.setdefault("session", session_file.stem)
    if "action" not in obj:
        print("ERROR: falta campo 'action'", file=sys.stderr)
        return 2

    with session_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
    print(f"OK seq={obj['seq']} -> {session_file}")
    return 0


def cmd_capture(args) -> int:
    sess_dir = CAPTURES_DIR / args.session
    sess_dir.mkdir(parents=True, exist_ok=True)
    existing = sorted(sess_dir.glob("*.http"))
    seq = len(existing) + 1
    host = args.url.split("://")[-1].split("/")[0]
    fname = f"{seq:04d}-{args.method.upper()}-{host}.http"
    path = sess_dir / fname

    req = pathlib.Path(args.request_file).read_text(encoding="utf-8", errors="replace") if args.request_file else ""
    resp = pathlib.Path(args.response_file).read_text(encoding="utf-8", errors="replace") if args.response_file else ""

    with path.open("w", encoding="utf-8") as fh:
        fh.write(f"### {seq:04d}  {_now()}  {args.method.upper()} {args.url}\n")
        fh.write(">>> REQUEST\n")
        fh.write(req.rstrip() + "\n\n")
        fh.write("<<< RESPONSE\n")
        fh.write(resp.rstrip() + "\n")
    # ruta relativa a la raiz, para usar como request_ref
    print(path.relative_to(ROOT).as_posix())
    return 0


def _read_actions(session_file: pathlib.Path):
    if not session_file.is_absolute():
        session_file = ROOT / session_file
    with session_file.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def cmd_timeline(args) -> int:
    for a in _read_actions(pathlib.Path(args.session)):
        extra = a.get("tool") or a.get("title") or a.get("summary") or a.get("note") or ""
        print(f"[{a.get('ts')}] #{a.get('seq'):>3} {a.get('action'):<14} {a.get('target','')}  {extra}")
    return 0


def cmd_findings(args) -> int:
    for a in _read_actions(pathlib.Path(args.session)):
        if a.get("action") == "finding":
            v = "validado" if a.get("validated") else "sin validar"
            print(f"[{a.get('severity','?').upper():>8}] {a.get('title')}  ({v})  ev={a.get('evidence_ref','-')}")
    return 0


def cmd_index(args) -> int:
    lines = ["# Indice de sesiones de pentest", "",
             "> Generado por `log_tools.py index`. La evidencia real NO se versiona (ver .gitignore).", ""]
    sessions = sorted(SESSIONS_DIR.glob("*.jsonl")) if SESSIONS_DIR.exists() else []
    if not sessions:
        lines.append("_(sin sesiones registradas aun)_")
    for sf in sessions:
        actions = list(_read_actions(sf))
        start = next((a for a in actions if a.get("action") == "session_start"), {})
        end = next((a for a in reversed(actions) if a.get("action") == "session_end"), {})
        findings = [a for a in actions if a.get("action") == "finding"]
        sev = {}
        for f in findings:
            sev[f.get("severity", "info")] = sev.get(f.get("severity", "info"), 0) + 1
        sev_str = ", ".join(f"{k}:{v}" for k, v in sev.items()) or "sin hallazgos"
        lines.append(f"## {sf.stem}")
        lines.append(f"- Target: `{start.get('target','?')}`  Engagement: `{start.get('engagement_id','?')}`")
        lines.append(f"- Acciones: {len(actions)}  Hallazgos: {len(findings)} ({sev_str})")
        if end:
            lines.append(f"- Cierre: {end.get('summary','-')}")
        lines.append("")
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    INDEX_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"OK -> {INDEX_PATH}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Persistencia del historial de ataques")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("append"); a.add_argument("session"); a.add_argument("--data"); a.set_defaults(fn=cmd_append)
    c = sub.add_parser("capture"); c.add_argument("session")
    c.add_argument("--method", required=True); c.add_argument("--url", required=True)
    c.add_argument("--request-file"); c.add_argument("--response-file"); c.set_defaults(fn=cmd_capture)
    t = sub.add_parser("timeline"); t.add_argument("session"); t.set_defaults(fn=cmd_timeline)
    f = sub.add_parser("findings"); f.add_argument("session"); f.set_defaults(fn=cmd_findings)
    i = sub.add_parser("index"); i.set_defaults(fn=cmd_index)

    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
