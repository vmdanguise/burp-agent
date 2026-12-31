# Integración ARTEX — 3 repos complementarios

> Auditoría de seguridad completada el 2026-12-31. Los 3 repos están limpios:
> sin código malicioso, sin prompt injection, sin backdoors, sin exfiltración.

## Repos instalados

| Repo | Versión | Stars | Rol | Licencia |
|------|---------|-------|-----|----------|
| [BaaRai/ARTEX](https://github.com/BaaRai/ARTEX) | v0.7.3 | ~60k | Principal: 23 skills, sandbox, egress-guard, wire, oob, codegraph, cloudgraph, adgraph, JEPA, knowledge taxonomy | AGPL-3.0 |
| [RuoJi6/ARTEX](https://github.com/RuoJi6/ARTEX) | v0.3.44 | ~4.6k | Dev original: intelligence module, confined FS tools, prohibited targets guard | AGPL-3.0 |
| [failsafe-security/artex](https://github.com/failsafe-security/artex) | v0.3.32 | ~1.5k | Fork auditado: OAST, replay (identity diff), HAR import, supply-chain hardened | AGPL-3.0 |

## Instalación

```powershell
powershell -ExecutionPolicy Bypass -File .\install-artex.ps1
```

Los repos se clonan en `vendor/artex/` y NO se versionan (están en `.gitignore`).

## Qué usamos de cada repo

### BaaRai — Módulos clave para nuestro agente

| Módulo | Qué aporta | Cómo lo usamos |
|--------|-----------|----------------|
| `skills/homoglyph/` | Generador de variantes IDN homoglyph | `phishing_recon.py` lo importa directamente |
| `skills/api-recon/` | Recon de APIs desde frontend JS | Referencia metodológica para el agente |
| `knowledge/` | MITRE ATT&CK (706), OWASP WSTG (133), CWE (956) | Clasificación de hallazgos |
| `wire/` | HTTP raw sin normalización | Referencia para smuggling/desync |
| `oob/` | OOB callbacks HTTP+DNS | Verificación de blind vulns (reemplaza Collaborator) |
| `enrich/` | DNS + HTTP enrichment | Referencia para enrich pipeline |
| `intercept/` | Reglas de intercepción (reverse shell detection, etc.) | Guardrails del agente |
| `agent/untrusted_prompt.go` | Anti-prompt-injection framework | Referencia de seguridad |
| `sandbox/` | Docker+K8s+Landlock isolation | Referencia para hardening |

### RuoJi6 — Módulos complementarios

| Módulo | Qué aporta |
|--------|-----------|
| `agent/prompt.go` → `prohibitedTargetsPromptBlock` | Red-line: .gov/.mil/.edu/hospitales/bancos |
| `intelligence/` | Feed de inteligencia integrado |
| `internal/toolguard/` → confined FS tools | Filesystem confinado para workers |

### failsafe — Módulos únicos

| Módulo | Qué aporta |
|--------|-----------|
| `oast/` | OAST HTTP callbacks (más simple que BaaRai, loopback-only) |
| `replay/` | Identity diff: comparar respuestas bajo distintas autenticaciones |
| `audit/` | Metodología de auditoría de supply chain |
| `tests/verify.sh` | Verificación de ausencia de backdoors conocidos |

## Auditoría de seguridad (resumen)

Cada repo fue escaneado en 7 categorías:

| Categoría | BaaRai | RuoJi6 | failsafe |
|-----------|--------|--------|----------|
| Prompt Injection | ✅ LIMPIO + defensas activas | ✅ LIMPIO + guardrails | ✅ LIMPIO + defensas |
| Reverse Shells / Backdoors | ✅ Solo en reglas de detección y mock data | ✅ Idem | ✅ + verificación de implants conocidos |
| Supply Chain | ✅ SHA-256 en cada descarga, images digest-pinned | ✅ Deps legítimas | ✅ Digest-pinned, registry-locked, --ignore-scripts |
| Data Exfiltration | ✅ Defensas activas (env scrubbing, SSRF guard) | ✅ Idem | ✅ Anti-exfil rules |
| Código Ofuscado | ✅ Ninguno | ✅ Ninguno | ✅ Ninguno |
| start.bat | ✅ Supervisor loop simple | ✅ Idem | ✅ Idem |
| Telemetría | ✅ Deshabilitada activamente | ✅ Solo GitHub releases | ✅ Self-update compilado off |

## Complementariedad

Los 3 repos comparten un core (planner→worker→finding, PostgreSQL, MITM proxy, MCP client)
pero divergen en:

- **BaaRai**: 20 módulos únicos (AD graphs, cloud priv esc, code audit, binary intel, JEPA, wire, sandbox)
- **failsafe**: identity diff (replay), OAST simplificado, audit trail
- **RuoJi6**: intelligence feed, confined FS, DeepSeek integration

Tener los 3 permite al agente referenciar la implementación más apropiada según la tarea.
