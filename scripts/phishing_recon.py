#!/usr/bin/env python3
"""
phishing_recon.py — Phishing domain & subdomain reconnaissance

Generates typosquat / homoglyph / bitsquat / TLD-swap candidates for a brand
domain, resolves which ones actually exist in DNS, enriches with WHOIS + TLS
metadata, and outputs a structured JSON report.

Usage:
    python scripts/phishing_recon.py --domain ayi.group [--subdomains sub1,sub2]
    python scripts/phishing_recon.py --domain ayi.group --ct-subdomains
    python scripts/phishing_recon.py --domain ayi.group --output reports/phishing-ayi.json

Part of pentest-agent. For authorized defensive use only.
Author: Vicente Matías Danguise (pentest-agent)
License: Same as pentest-agent project.
"""

import argparse
import datetime
import hashlib
import itertools
import json
import os
import re
import socket
import ssl
import struct
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Optional: reuse ARTEX homoglyph generator if available
# ---------------------------------------------------------------------------
_ARTEX_HOMOGLYPH = Path(__file__).resolve().parent.parent / "vendor" / "artex" / "BaaRai" / "skills" / "homoglyph" / "scripts"

if _ARTEX_HOMOGLYPH.is_dir():
    sys.path.insert(0, str(_ARTEX_HOMOGLYPH))
    try:
        import homoglyph as _artex_hg  # type: ignore
    except ImportError:
        _artex_hg = None
else:
    _artex_hg = None


# ===== Constants =====

POPULAR_TLDS = [
    "com", "net", "org", "io", "co", "info", "biz", "xyz", "online",
    "site", "tech", "app", "dev", "cloud", "group", "team", "work",
    "agency", "services", "solutions", "digital", "media", "studio",
    "consulting", "ventures", "global", "world", "international",
    "pro", "us", "eu", "uk", "de", "fr", "es", "it", "ar", "br",
    "mx", "cl", "co.uk", "com.ar", "com.br", "com.mx",
]

KEYBOARD_NEIGHBORS = {
    "q": "wa", "w": "qeas", "e": "wrds", "r": "etdf", "t": "ryfg",
    "y": "tugh", "u": "yijh", "i": "uojk", "o": "iplk", "p": "ol",
    "a": "qwsz", "s": "weadxz", "d": "ersfxc", "f": "rtdgcv",
    "g": "tyfhvb", "h": "yugjbn", "j": "uihknm", "k": "oijlm",
    "l": "opk", "z": "asx", "x": "zsdc", "c": "xdfv", "v": "cfgb",
    "b": "vghn", "n": "bhjm", "m": "njk",
}

COMMON_PHISH_PREFIXES = [
    "login", "signin", "secure", "account", "auth", "portal",
    "my", "mail", "webmail", "admin", "support", "help",
    "update", "verify", "confirm", "pay", "billing",
]

COMMON_PHISH_SUFFIXES = [
    "login", "signin", "secure", "online", "web", "app",
    "portal", "auth", "account", "service", "help", "support",
    "verify", "update", "mail", "cloud", "cdn", "api",
]


# ===== Domain mutation generators =====

def _sld_tld(domain: str) -> tuple[str, str]:
    """Split domain into second-level-domain and TLD."""
    parts = domain.rsplit(".", 1)
    if len(parts) == 2:
        return parts[0], parts[1]
    return domain, ""


def gen_typosquat(domain: str) -> list[dict[str, str]]:
    """Character substitution, omission, insertion, transposition, repetition."""
    sld, tld = _sld_tld(domain)
    candidates = []

    # Omission
    for i in range(len(sld)):
        c = sld[:i] + sld[i + 1:]
        if c:
            candidates.append({"domain": f"{c}.{tld}", "technique": "char-omission", "detail": f"removed '{sld[i]}' at pos {i}"})

    # Repetition
    for i in range(len(sld)):
        c = sld[:i] + sld[i] + sld[i:]
        candidates.append({"domain": f"{c}.{tld}", "technique": "char-repetition", "detail": f"doubled '{sld[i]}' at pos {i}"})

    # Transposition
    for i in range(len(sld) - 1):
        c = list(sld)
        c[i], c[i + 1] = c[i + 1], c[i]
        candidates.append({"domain": f"{''.join(c)}.{tld}", "technique": "char-transposition", "detail": f"swapped pos {i},{i+1}"})

    # Keyboard neighbors
    for i in range(len(sld)):
        ch = sld[i].lower()
        if ch in KEYBOARD_NEIGHBORS:
            for neighbor in KEYBOARD_NEIGHBORS[ch]:
                c = sld[:i] + neighbor + sld[i + 1:]
                candidates.append({"domain": f"{c}.{tld}", "technique": "keyboard-neighbor", "detail": f"'{sld[i]}'->'{neighbor}' at pos {i}"})

    return candidates


def gen_homoglyph(domain: str) -> list[dict[str, str]]:
    """IDN homoglyph variants — uses ARTEX generator if available, else built-in."""
    sld, tld = _sld_tld(domain)
    candidates = []

    if _artex_hg:
        for policy in ("cyrillic", "greek"):
            try:
                result = _artex_hg.generate_vectors(sld, policy=policy, max_variants=10)
                for v in result.get("variants", []):
                    idn = v["variant"]
                    try:
                        punycode = idn.encode("idna").decode("ascii")
                    except (UnicodeError, UnicodeDecodeError):
                        punycode = idn
                    candidates.append({
                        "domain": f"{punycode}.{tld}",
                        "display": f"{idn}.{tld}",
                        "technique": f"homoglyph-{policy}",
                        "detail": json.dumps(v["mappings"], ensure_ascii=False),
                    })
            except (ValueError, Exception):
                continue
    else:
        # Fallback: basic Cyrillic confusables
        _basic = {"a": "\u0430", "c": "\u0441", "e": "\u0435", "o": "\u043e",
                  "p": "\u0440", "s": "\u0455", "x": "\u0445", "i": "\u0456"}
        for i, ch in enumerate(sld):
            if ch.lower() in _basic:
                c = list(sld)
                c[i] = _basic[ch.lower()]
                idn = "".join(c)
                try:
                    punycode = idn.encode("idna").decode("ascii")
                except (UnicodeError, UnicodeDecodeError):
                    punycode = idn
                candidates.append({
                    "domain": f"{punycode}.{tld}",
                    "display": f"{idn}.{tld}",
                    "technique": "homoglyph-cyrillic",
                    "detail": f"'{ch}'->'{_basic[ch.lower()]}' at pos {i}",
                })

    return candidates


def gen_tld_swap(domain: str) -> list[dict[str, str]]:
    """Replace TLD with popular alternatives."""
    sld, tld = _sld_tld(domain)
    candidates = []
    for new_tld in POPULAR_TLDS:
        if new_tld != tld:
            candidates.append({"domain": f"{sld}.{new_tld}", "technique": "tld-swap", "detail": f".{tld} -> .{new_tld}"})
    return candidates


def gen_bitsquat(domain: str) -> list[dict[str, str]]:
    """Single-bit flip in each character of the SLD."""
    sld, tld = _sld_tld(domain)
    candidates = []
    for i, ch in enumerate(sld):
        for bit in range(8):
            flipped = chr(ord(ch) ^ (1 << bit))
            if flipped.isalnum() and flipped != ch and flipped.isascii():
                c = sld[:i] + flipped + sld[i + 1:]
                candidates.append({"domain": f"{c}.{tld}", "technique": "bitsquat", "detail": f"bit {bit} flip '{ch}'->'{flipped}' at pos {i}"})
    return candidates


def gen_hyphenation(domain: str) -> list[dict[str, str]]:
    """Insert hyphens between characters."""
    sld, tld = _sld_tld(domain)
    candidates = []
    for i in range(1, len(sld)):
        c = sld[:i] + "-" + sld[i:]
        candidates.append({"domain": f"{c}.{tld}", "technique": "hyphenation", "detail": f"hyphen after pos {i-1}"})
    return candidates


def gen_subdomain_phish(domain: str) -> list[dict[str, str]]:
    """Common phishing subdomains: login.brand.tld, brand-login.tld, etc."""
    sld, tld = _sld_tld(domain)
    candidates = []

    for prefix in COMMON_PHISH_PREFIXES:
        candidates.append({"domain": f"{prefix}.{sld}.{tld}", "technique": "subdomain-prefix", "detail": f"{prefix}.{domain}"})
        candidates.append({"domain": f"{prefix}-{sld}.{tld}", "technique": "hyphen-prefix", "detail": f"{prefix}-{sld}.{tld}"})

    for suffix in COMMON_PHISH_SUFFIXES:
        candidates.append({"domain": f"{sld}-{suffix}.{tld}", "technique": "hyphen-suffix", "detail": f"{sld}-{suffix}.{tld}"})

    return candidates


def gen_all_candidates(domain: str) -> list[dict[str, str]]:
    """Generate all phishing domain candidates, deduplicated."""
    all_cands: list[dict[str, str]] = []
    all_cands.extend(gen_typosquat(domain))
    all_cands.extend(gen_homoglyph(domain))
    all_cands.extend(gen_tld_swap(domain))
    all_cands.extend(gen_bitsquat(domain))
    all_cands.extend(gen_hyphenation(domain))
    all_cands.extend(gen_subdomain_phish(domain))

    # Deduplicate by domain; also ignore the legitimate www.<domain> variant
    seen: set[str] = {domain.lower(), f"www.{domain.lower()}"}
    unique = []
    for c in all_cands:
        d = c["domain"].lower()
        if d not in seen and d != domain.lower():
            seen.add(d)
            unique.append(c)
    return unique


# ===== DNS resolution =====

def resolve_domain(candidate: dict[str, str], timeout: float = 3.0) -> dict[str, Any]:
    """Check if a candidate domain resolves in DNS."""
    d = candidate["domain"]
    # Strip subdomains for simple resolution
    try:
        socket.setdefaulttimeout(timeout)
        ips = socket.getaddrinfo(d, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
        addrs = sorted({addr[4][0] for addr in ips})
        if addrs:
            return {**candidate, "resolves": True, "ips": addrs}
    except (socket.gaierror, socket.timeout, OSError):
        pass
    return {**candidate, "resolves": False, "ips": []}


def resolve_batch(candidates: list[dict[str, str]], workers: int = 20) -> list[dict[str, Any]]:
    """Resolve candidates in parallel."""
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(resolve_domain, c): c for c in candidates}
        for f in as_completed(futures):
            try:
                results.append(f.result())
            except Exception:
                results.append({**futures[f], "resolves": False, "ips": [], "error": "timeout"})
    return results


# ===== TLS certificate info =====

def get_tls_info(domain: str, port: int = 443, timeout: float = 5.0) -> dict[str, Any]:
    """Grab TLS certificate metadata for a resolved domain."""
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with socket.create_connection((domain, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert(binary_form=True)
                if cert:
                    # Parse DER cert for basic info
                    sha256 = hashlib.sha256(cert).hexdigest()
                    # Try to get the text cert
                    pem_cert = ssock.getpeercert()
                    subject = dict(x[0] for x in pem_cert.get("subject", ())) if pem_cert else {}
                    issuer = dict(x[0] for x in pem_cert.get("issuer", ())) if pem_cert else {}
                    san = []
                    if pem_cert:
                        for _type, value in pem_cert.get("subjectAltName", ()):
                            san.append(value)
                    return {
                        "has_tls": True,
                        "subject_cn": subject.get("commonName", ""),
                        "issuer_cn": issuer.get("commonName", ""),
                        "issuer_org": issuer.get("organizationName", ""),
                        "san": san,
                        "not_before": pem_cert.get("notBefore", "") if pem_cert else "",
                        "not_after": pem_cert.get("notAfter", "") if pem_cert else "",
                        "sha256": sha256,
                    }
    except Exception:
        pass
    return {"has_tls": False}


# ===== Certificate Transparency log search =====

def ct_search(domain: str) -> list[str]:
    """Search crt.sh for subdomains via Certificate Transparency logs."""
    import urllib.request
    url = f"https://crt.sh/?q=%.{domain}&output=json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "pentest-agent/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            names: set[str] = set()
            for entry in data:
                for name in entry.get("name_value", "").split("\n"):
                    name = name.strip().lower()
                    if name and "*" not in name:
                        names.add(name)
            return sorted(names)
    except Exception:
        return []


# ===== subfinder integration =====

def subfinder_enum(domain: str) -> list[str]:
    """Use subfinder (if in PATH) to enumerate subdomains."""
    try:
        result = subprocess.run(
            ["subfinder", "-d", domain, "-silent", "-timeout", "30"],
            capture_output=True, text=True, timeout=60,
        )
        if result.returncode == 0:
            return sorted(set(line.strip() for line in result.stdout.splitlines() if line.strip()))
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return []


# ===== Risk scoring =====

def score_risk(candidate: dict[str, Any], original_domain: str) -> int:
    """Score phishing risk 0-100 based on multiple signals."""
    score = 0

    if not candidate.get("resolves"):
        return 0  # doesn't exist = no immediate risk

    # Exists in DNS: base risk
    score += 30

    # Has TLS (more convincing phish)
    tls = candidate.get("tls", {})
    if tls.get("has_tls"):
        score += 15
        # Free cert (Let's Encrypt) is cheap for phishers
        issuer = tls.get("issuer_org", "").lower()
        if "let's encrypt" in issuer or "zerossl" in issuer or "buypass" in issuer:
            score += 5
        # Recent cert = may be freshly registered
        not_before = tls.get("not_before", "")
        if not_before:
            try:
                # Format: "Mon DD HH:MM:SS YYYY GMT"
                cert_date = datetime.datetime.strptime(not_before, "%b %d %H:%M:%S %Y %Z")
                age_days = (datetime.datetime.utcnow() - cert_date).days
                if age_days < 30:
                    score += 15
                elif age_days < 90:
                    score += 10
            except (ValueError, TypeError):
                pass

    # Technique risk weighting
    technique = candidate.get("technique", "")
    if "homoglyph" in technique:
        score += 20  # hardest to spot visually
    elif technique in ("char-omission", "char-transposition"):
        score += 15
    elif technique == "keyboard-neighbor":
        score += 12
    elif technique in ("hyphen-prefix", "hyphen-suffix", "subdomain-prefix"):
        score += 10
    elif technique == "tld-swap":
        score += 8
    elif technique == "bitsquat":
        score += 5

    # Different IP than original
    # (we don't resolve the original here — caller can enhance)

    return min(score, 100)


# ===== WHOIS check (basic, via system whois) =====

def whois_creation_date(domain: str) -> str | None:
    """Try to extract creation date from whois."""
    try:
        result = subprocess.run(
            ["whois", domain], capture_output=True, text=True, timeout=15,
        )
        for line in result.stdout.splitlines():
            lower = line.lower()
            if "creation date" in lower or "created" in lower or "registration date" in lower:
                parts = line.split(":", 1)
                if len(parts) == 2:
                    return parts[1].strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return None


# ===== Main pipeline =====

def run_phishing_recon(
    domain: str,
    subdomains: list[str] | None = None,
    use_ct: bool = False,
    use_subfinder: bool = False,
    resolve_workers: int = 20,
    enrich_tls: bool = True,
    enrich_whois: bool = False,
    max_candidates: int = 2000,
) -> dict[str, Any]:
    """Run the full phishing reconnaissance pipeline."""
    start_time = datetime.datetime.utcnow()

    # 1. Generate candidates for the main domain
    print(f"[*] Generating phishing candidates for {domain}...")
    candidates = gen_all_candidates(domain)

    # 2. Also generate for known subdomains
    all_subdomains: set[str] = set()
    if subdomains:
        all_subdomains.update(subdomains)

    if use_ct:
        print(f"[*] Searching Certificate Transparency logs for {domain}...")
        ct_subs = ct_search(domain)
        all_subdomains.update(ct_subs)
        print(f"    Found {len(ct_subs)} subdomains in CT logs")

    if use_subfinder:
        print(f"[*] Running subfinder for {domain}...")
        sf_subs = subfinder_enum(domain)
        all_subdomains.update(sf_subs)
        print(f"    Found {len(sf_subs)} subdomains via subfinder")

    # Generate candidates for subdomains too (phishers often target login.brand.tld)
    for sub in sorted(all_subdomains):
        if sub != domain:
            sub_cands = gen_typosquat(sub)
            candidates.extend(sub_cands[:20])  # limit per subdomain

    # Deduplicate
    seen: set[str] = {domain}
    unique: list[dict[str, str]] = []
    for c in candidates:
        d = c["domain"].lower()
        if d not in seen:
            seen.add(d)
            unique.append(c)

    if len(unique) > max_candidates:
        unique = unique[:max_candidates]

    total = len(unique)
    print(f"[*] Generated {total} unique candidates (capped at {max_candidates})")

    # 3. DNS resolution
    print(f"[*] Resolving {total} candidates ({resolve_workers} threads)...")
    resolved = resolve_batch(unique, workers=resolve_workers)

    alive = [r for r in resolved if r.get("resolves")]
    print(f"[!] {len(alive)} candidates resolve in DNS!")

    # 4. Enrich alive domains
    if enrich_tls and alive:
        print(f"[*] Fetching TLS info for {len(alive)} alive domains...")
        with ThreadPoolExecutor(max_workers=10) as pool:
            tls_futures = {pool.submit(get_tls_info, r["domain"]): r for r in alive}
            for f in as_completed(tls_futures):
                r = tls_futures[f]
                try:
                    r["tls"] = f.result()
                except Exception:
                    r["tls"] = {"has_tls": False}

    if enrich_whois and alive:
        print(f"[*] WHOIS lookup for {len(alive)} alive domains...")
        for r in alive:
            created = whois_creation_date(r["domain"])
            if created:
                r["whois_created"] = created

    # 5. Risk scoring
    for r in alive:
        r["risk_score"] = score_risk(r, domain)

    alive.sort(key=lambda x: x.get("risk_score", 0), reverse=True)

    # 6. Summary stats
    by_technique: dict[str, int] = {}
    for r in alive:
        t = r.get("technique", "unknown")
        by_technique[t] = by_technique.get(t, 0) + 1

    high_risk = [r for r in alive if r.get("risk_score", 0) >= 60]
    medium_risk = [r for r in alive if 30 <= r.get("risk_score", 0) < 60]

    end_time = datetime.datetime.utcnow()

    report = {
        "meta": {
            "tool": "phishing_recon.py",
            "version": "1.0.0",
            "target_domain": domain,
            "timestamp": start_time.isoformat() + "Z",
            "duration_seconds": (end_time - start_time).total_seconds(),
            "artex_homoglyph": _artex_hg is not None,
        },
        "summary": {
            "candidates_generated": total,
            "candidates_alive": len(alive),
            "high_risk": len(high_risk),
            "medium_risk": len(medium_risk),
            "subdomains_checked": len(all_subdomains),
            "by_technique": by_technique,
        },
        "subdomains_discovered": sorted(all_subdomains),
        "high_risk_domains": high_risk,
        "medium_risk_domains": medium_risk,
        "all_alive_domains": alive,
    }

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Phishing domain & subdomain reconnaissance for authorized defensive testing."
    )
    parser.add_argument("--domain", required=True, help="Target brand domain (e.g., ayi.group)")
    parser.add_argument("--subdomains", default="", help="Comma-separated known subdomains")
    parser.add_argument("--ct-subdomains", action="store_true", help="Search Certificate Transparency logs")
    parser.add_argument("--use-subfinder", action="store_true", help="Use subfinder for subdomain enum")
    parser.add_argument("--workers", type=int, default=20, help="DNS resolution threads (default: 20)")
    parser.add_argument("--tls", action="store_true", default=True, help="Enrich with TLS info (default: on)")
    parser.add_argument("--no-tls", action="store_true", help="Skip TLS enrichment")
    parser.add_argument("--whois", action="store_true", help="Enrich with WHOIS creation date")
    parser.add_argument("--max-candidates", type=int, default=2000, help="Max candidates to check")
    parser.add_argument("--output", default="", help="Output JSON file path")
    parser.add_argument("--markdown", default="", help="Output Markdown report path")
    args = parser.parse_args(argv)

    subs = [s.strip() for s in args.subdomains.split(",") if s.strip()] if args.subdomains else None

    report = run_phishing_recon(
        domain=args.domain,
        subdomains=subs,
        use_ct=args.ct_subdomains,
        use_subfinder=args.use_subfinder,
        resolve_workers=args.workers,
        enrich_tls=not args.no_tls,
        enrich_whois=args.whois,
        max_candidates=args.max_candidates,
    )

    # JSON output
    output_json = json.dumps(report, indent=2, ensure_ascii=False, default=str)

    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(output_json, encoding="utf-8")
        print(f"\n[+] JSON report saved to {args.output}")
    else:
        print("\n" + output_json)

    # Markdown report
    if args.markdown:
        md = generate_markdown_report(report)
        Path(args.markdown).parent.mkdir(parents=True, exist_ok=True)
        Path(args.markdown).write_text(md, encoding="utf-8")
        print(f"[+] Markdown report saved to {args.markdown}")

    # Summary
    s = report["summary"]
    print(f"\n{'='*60}")
    print(f"  Phishing Recon Summary for {args.domain}")
    print(f"{'='*60}")
    print(f"  Candidates generated:  {s['candidates_generated']}")
    print(f"  Alive (resolve DNS):   {s['candidates_alive']}")
    print(f"  HIGH risk (>=60):      {s['high_risk']}")
    print(f"  MEDIUM risk (30-59):   {s['medium_risk']}")
    if s["by_technique"]:
        print(f"  By technique:")
        for t, count in sorted(s["by_technique"].items(), key=lambda x: -x[1]):
            print(f"    {t}: {count}")
    print(f"{'='*60}")

    return 0


def generate_markdown_report(report: dict[str, Any]) -> str:
    """Generate a Markdown report from the phishing recon results."""
    domain = report["meta"]["target_domain"]
    s = report["summary"]
    lines = [
        f"# Phishing Domain Reconnaissance — {domain}",
        "",
        f"**Date:** {report['meta']['timestamp']}  ",
        f"**Duration:** {report['meta']['duration_seconds']:.1f}s  ",
        f"**ARTEX homoglyph integration:** {'Yes' if report['meta']['artex_homoglyph'] else 'No'}  ",
        "",
        "## Executive Summary",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Candidates generated | {s['candidates_generated']} |",
        f"| Alive (resolve in DNS) | **{s['candidates_alive']}** |",
        f"| HIGH risk (score ≥ 60) | **{s['high_risk']}** |",
        f"| MEDIUM risk (30-59) | {s['medium_risk']} |",
        f"| Subdomains discovered | {s['subdomains_checked']} |",
        "",
    ]

    if report.get("high_risk_domains"):
        lines.append("## ⚠️ High Risk Domains")
        lines.append("")
        lines.append("| Domain | Technique | Risk | IPs | TLS | Detail |")
        lines.append("|--------|-----------|------|-----|-----|--------|")
        for d in report["high_risk_domains"]:
            tls_status = "✅" if d.get("tls", {}).get("has_tls") else "❌"
            ips = ", ".join(d.get("ips", [])[:3])
            lines.append(f"| `{d['domain']}` | {d['technique']} | **{d.get('risk_score', 0)}** | {ips} | {tls_status} | {d.get('detail', '')} |")
        lines.append("")

    if report.get("medium_risk_domains"):
        lines.append("## ⚡ Medium Risk Domains")
        lines.append("")
        lines.append("| Domain | Technique | Risk | IPs | TLS |")
        lines.append("|--------|-----------|------|-----|-----|")
        for d in report["medium_risk_domains"][:30]:
            tls_status = "✅" if d.get("tls", {}).get("has_tls") else "❌"
            ips = ", ".join(d.get("ips", [])[:3])
            lines.append(f"| `{d['domain']}` | {d['technique']} | {d.get('risk_score', 0)} | {ips} | {tls_status} |")
        if len(report["medium_risk_domains"]) > 30:
            lines.append(f"| ... | | | | | *(+{len(report['medium_risk_domains']) - 30} more)* |")
        lines.append("")

    if report.get("subdomains_discovered"):
        lines.append("## Subdomains Discovered")
        lines.append("")
        for sub in report["subdomains_discovered"][:50]:
            lines.append(f"- `{sub}`")
        if len(report["subdomains_discovered"]) > 50:
            lines.append(f"- *(+{len(report['subdomains_discovered']) - 50} more)*")
        lines.append("")

    if s.get("by_technique"):
        lines.append("## Alive by Technique")
        lines.append("")
        lines.append("| Technique | Count |")
        lines.append("|-----------|-------|")
        for t, count in sorted(s["by_technique"].items(), key=lambda x: -x[1]):
            lines.append(f"| {t} | {count} |")
        lines.append("")

    lines.append("## Recommendations")
    lines.append("")
    lines.append("1. **Register** high-risk lookalike domains defensively")
    lines.append("2. **Monitor** CT logs and passive DNS for new registrations")
    lines.append("3. **Report** active phishing domains to registrars (abuse@)")
    lines.append("4. **Implement** DMARC/SPF/DKIM to prevent email spoofing")
    lines.append("5. **Alert** users about known phishing domains")
    lines.append("6. **Consider** brand monitoring services for ongoing protection")
    lines.append("")
    lines.append("---")
    lines.append(f"*Generated by pentest-agent phishing_recon.py v1.0.0*")

    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
