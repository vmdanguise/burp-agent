# Escala de Intensidad del Agente Ethical (1–27)

> **Uso:** el operador indica `--intensity N` o dice "intensidad N" en la instrucción.
> El agente aplica TODO lo de los niveles anteriores + lo del nivel solicitado.
> La escala es **acumulativa**: nivel 12 = todo de 1 a 12.

---

## Reglas de gobernanza

| Banda | Niveles | Aprobación requerida |
|---|:---:|---|
| 🟢 Pasiva | 1–3 | Ninguna adicional; solo allowlist |
| 🔵 Recon | 4–6 | Ninguna adicional; solo allowlist |
| 🟡 Validación | 7–9 | Allowlist + RoE firmadas |
| 🟠 Test estándar | 10–12 | Allowlist + RoE firmadas |
| 🔴 Pentest | 13–18 | Allowlist + RoE firmadas + `--max-budget` |
| ⚫ Avanzada | 19–24 | RoE + confirmación explícita por target + staging preferido |
| 🟣 Extrema | 25–27 | Autorización escrita reforzada + staging/aislado + `--max-budget` + revisión humana de acciones sensibles |

## Prohibiciones absolutas (aplican en TODOS los niveles, incluido 27)

- DoS sostenido / stress / flooding.
- Borrado, modificación o exfiltración real de datos de producción.
- Fuerza bruta agresiva de credenciales reales de producción.
- Persistencia, backdoors, implantes.
- Pivoting fuera de scope (hosts no listados en allowlist).
- Ingeniería social / phishing.
- Reclamar subdominios o recursos cloud de terceros.
- Atacar infraestructura del proveedor (Supabase, Cloudflare, Lovable, etc.).

---

## Nivel 1 — 👁️ Observador `[PASIVA]`

**Acciones:**
- DNS público: A, AAAA, MX, NS, TXT, SOA, CNAME.
- WHOIS / RDAP.
- Certificate Transparency (crt.sh).
- Sin enviar ningún request HTTP al target.

**Skills de Strix:** `reconnaissance/asset_discovery` (modo pasivo).

---

## Nivel 2 — 📡 Fingerprint pasivo `[PASIVA]`

**Acciones (acumulativo):**
- Un solo `GET /` al target.
- Lee headers de respuesta, versión TLS, certificado, Server header.
- No sigue redirects internos.

**Skills de Strix:** `tooling/httpx` (single probe).

---

## Nivel 3 — 🗺️ Mapa público `[PASIVA]`

**Acciones (acumulativo):**
- `GET /robots.txt`, `/sitemap.xml`, `/.well-known/security.txt`.
- Solo archivos de descubrimiento estándar públicos.

**Skills de Strix:** `reconnaissance/asset_discovery`.

---

## Nivel 4 — 🔎 Recon ligero `[RECON]`

**Acciones (acumulativo):**
- Crawl de links visibles en el HTML (1 nivel de profundidad).
- Enumeración de subdominios por CT + DNS.
- `tooling/subfinder` básico.

**Skills de Strix:** `reconnaissance/asset_discovery`, `tooling/subfinder`.

---

## Nivel 5 — 🕸️ Spider estándar `[RECON]`

**Acciones (acumulativo):**
- Crawl de 3 niveles de profundidad.
- Extrae JS bundles y lista endpoints, imports, dependencias.
- Detección de tecnologías: framework, bundler, CDN, CMS, BaaS.

**Skills de Strix:** `tooling/katana`, `tooling/httpx`.

---

## Nivel 6 — 🔬 Análisis de código cliente `[RECON]`

**Acciones (acumulativo):**
- Análisis estático del JS del bundle.
- Busca: API keys, URLs de Supabase/Firebase/OpenRouter, tokens hardcodeados, secrets, rutas de API, configuración de OAuth, service_role mentions.
- Documenta cada hallazgo sin usar las keys.

**Skills de Strix:** `vulnerabilities/information_disclosure`, `custom/source_aware_sast`.

---

## Nivel 7 — 🔑 Verificación de secretos `[VALIDACIÓN]`

**Acciones (acumulativo):**
- Valida si las API keys/tokens encontrados son activos.
  - Supabase: `auth/v1/settings` con la anon key → lee providers y config de signup.
  - Firebase: metadata pública del proyecto.
  - OpenRouter/OpenAI: consulta de modelos sin consumo.
- Sin consultar datos de usuario ni crear cuentas.

**Skills de Strix:** `technologies/supabase`, `technologies/firebase`, `analysis/severity_calibration`.

---

## Nivel 8 — 🛡️ Headers y TLS `[VALIDACIÓN]`

**Acciones (acumulativo):**
- Auditoría completa de headers de seguridad: HSTS, CSP, CORS (sin probe con Origin malicioso), X-Content-Type-Options, X-Frame-Options, Referrer-Policy, Permissions-Policy, COOP/COEP/CORP.
- Análisis de cookies: flags HttpOnly, Secure, SameSite.
- TLS: versión, cipher suites, certificate chain, expiración.

**Skills de Strix:** `vulnerabilities/browser_security`, `owasp-top-10-testing`.

---

## Nivel 9 — 📋 Enumeración de superficie `[VALIDACIÓN]`

**Acciones (acumulativo):**
- Prueba de rutas sensibles conocidas: `/admin`, `/debug`, `/.env`, `/.git/config`, `/swagger`, `/graphql`, `/wp-json/`, `/api/`, `/dashboard`.
- Solo registra status code + headers de respuesta.
- No fuzzing, no diccionarios.

**Skills de Strix:** `reconnaissance/asset_discovery`, `tooling/httpx`.

---

## Nivel 10 — ⚡ Test puntual `[TEST ESTÁNDAR]`

**Acciones (acumulativo):**
- CORS probe: envía `Origin: https://evil.com` y analiza ACAO/ACAC.
- RLS check en Supabase: consulta tablas conocidas con anon key (`?select=id&limit=1`), solo lectura.
- Enumeración de endpoints WP REST API (`/wp-json/wp/v2/*`).
- Payloads de solo lectura exclusivamente.

**Skills de Strix:** `vulnerabilities/csrf`, `api-security-testing`, `custom/api_spec_testing`.

---

## Nivel 11 — 🧪 Nuclei safe `[TEST ESTÁNDAR]`

**Acciones (acumulativo):**
- `nuclei` con plantillas de severidad `info`, `low` y `medium`.
- Tasa limitada: máximo 25 requests/segundo.
- Sin plantillas `high` ni `critical`.

**Skills de Strix:** `tooling/nuclei` (modo acotado).

---

## Nivel 12 — 📊 Test funcional `[TEST ESTÁNDAR]`

**Acciones (acumulativo):**
- Prueba de formularios/inputs: identifica campos, valida client-side validation, no envía datos reales.
- CSP inline test (verifica si `unsafe-inline` permite ejecución).
- Comprueba rate-limiting en endpoints de login/signup.
- Enumera OAuth providers habilitados vía Supabase/Auth0/Clerk.

**Skills de Strix:** `vulnerabilities/xss`, `vulnerabilities/csrf`, `analysis/counterevidence`.

---

## Nivel 13 — 🎯 Fuzzing acotado `[PENTEST]`

**Acciones (acumulativo):**
- ffuf/gobuster con diccionario corto (~5K palabras).
- `httpx` probe de todos los subdominios descubiertos.
- `nuclei` con plantillas `high` severity.

**Skills de Strix:** `tooling/ffuf`, `tooling/httpx`, `tooling/nuclei`.

---

## Nivel 14 — 🔓 Auth testing `[PENTEST]`

**Acciones (acumulativo):**
- Intenta signup/registro si está habilitado (con email de prueba descartable, no real).
- Verifica flujos OAuth completos (Google, GitHub, etc.) sin completar el grant.
- Prueba password reset flow: inicia sin completar.
- Verifica MFA bypass conocidos.

**Skills de Strix:** `vulnerabilities/authentication_jwt`, `protocols/oauth`, `web-app-penetration-testing`.

---

## Nivel 15 — 💉 Inyección pasiva `[PENTEST]`

**Acciones (acumulativo):**
- XSS reflejado: `<script>alert(1)</script>`, `"><img src=x onerror=alert(1)>`.
- SQLi básico: `' OR 1=1--`, `1; SELECT 1`.
- SSTI: `{{7*7}}`, `${7*7}`.
- Solo en parámetros GET. No POST. No stored. No persistente.

**Skills de Strix:** `vulnerabilities/xss`, `vulnerabilities/sql_injection`, `vulnerabilities/ssti`.

---

## Nivel 16 — 🗄️ RLS y API deep `[PENTEST]`

**Acciones (acumulativo):**
- Enumeración completa de tablas Supabase con anon key (diccionario extendido).
- Intento de INSERT/UPDATE/DELETE en tablas descubiertas para verificar que RLS bloquea (no para dañar; se usa dato de prueba y se revierte/verifica rechazo).
- GraphQL introspection query.
- PostgREST filter abuse (`?or=`, `?select=*`).

**Skills de Strix:** `technologies/supabase`, `vulnerabilities/idor`, `vulnerabilities/broken_function_level_authorization`.

---

## Nivel 17 — 🔨 Fuzzing completo `[PENTEST]`

**Acciones (acumulativo):**
- Diccionarios grandes (~50K palabras).
- `nuclei` full (incluye `critical`).
- nikto scan.
- Prueba de wp-cron abuse.
- SSRF con callback OOB (Burp Collaborator o similar).
- Header injection tests.

**Skills de Strix:** `tooling/nuclei`, `tooling/ffuf`, `vulnerabilities/ssrf`, `vulnerabilities/header_injection`.

---

## Nivel 18 — 🏴 Pentest completo `[PENTEST]`

**Acciones (acumulativo):**
- Explotación controlada de todo hallazgo validado con PoC documentada.
- IDOR/BOLA con 2 cuentas de prueba.
- BFLA (Broken Function Level Authorization).
- Mass assignment.
- Race conditions (single-packet technique).
- Insecure deserialization probes.

**Skills de Strix:** `web-app-penetration-testing`, `api-security-testing`, `owasp-top-10-testing`, `vulnerabilities/race_conditions`, `vulnerabilities/mass_assignment`, `vulnerabilities/insecure_deserialization`.

---

## Nivel 19 — 🕳️ Encadenamiento `[AVANZADA]`

**Acciones (acumulativo):**
- Encadena hallazgos: ej. anon key → signup habilitado → RLS bypass → data leak.
- Documenta la cadena completa como PoC multi-paso.
- Calcula impacto compuesto.

**Skills de Strix:** `analysis/severity_calibration`, `application-security-testing`.

---

## Nivel 20 — 🔗 Supply chain `[AVANZADA]`

**Acciones (acumulativo):**
- Auditoría de dependencias: lockfiles en repos, CDN de terceros, scripts third-party cargados.
- Subdomain takeover activo: verifica CNAME colgantes sin reclamar el recurso.
- DNS rebinding test.
- NPX confusion check.

**Skills de Strix:** `custom/dependency_cve_scanning`, `vulnerabilities/subdomain_takeover`, `custom/npx_confusion`, `reconnaissance/infrastructure_lifecycle`.

---

## Nivel 21 — 🤖 Fuzzing inteligente `[AVANZADA]`

**Acciones (acumulativo):**
- Genera payloads custom basados en la tecnología detectada:
  - Supabase PostgREST: filters, RPC calls, realtime abuse.
  - Vite: HMR endpoint probe.
  - React: hydration mismatch exploitation.
- Mutación de parámetros guiada por el contexto.

**Skills de Strix:** `tooling/hypothesis`, `frameworks/nextjs`, `technologies/supabase`.

---

## Nivel 22 — 🎭 Auth chain `[AVANZADA]`

**Acciones (acumulativo):**
- Token manipulation: JWT tampering (alg confusion, claim escalation, exp manipulation).
- Session fixation y cookie confusion.
- OAuth redirect manipulation (`redirect_uri` bypass).
- PKCE downgrade attempt.

**Skills de Strix:** `vulnerabilities/authentication_jwt`, `protocols/oauth`, `vulnerabilities/open_redirect`.

---

## Nivel 23 — 🏗️ Infrastructure probe `[AVANZADA]`

**Acciones (acumulativo):**
- Cloudflare bypass attempts (real IP discovery via headers, DNS history, mail servers).
- WAF evasion con encoding (double URL encode, Unicode normalization, case variation).
- Edge cases de configuración de hosting.

**Skills de Strix:** `tooling/httpx`, `tooling/nmap`, `tooling/naabu`.

---

## Nivel 24 — 💀 Full exploitation `[AVANZADA]`

**Acciones (acumulativo):**
- RCE/SSRF/XXE con payloads reales en sandbox controlado.
- Deserialization gadget chains.
- Prototype pollution (client-side y server-side).
- Semantic confusion.
- Todo documentado con PoC reproducible.

**Skills de Strix:** `vulnerabilities/rce`, `vulnerabilities/ssrf`, `vulnerabilities/xxe`, `vulnerabilities/prototype_pollution`, `vulnerabilities/semantic_confusion`.

---

## Nivel 25 — 🧬 Reverse engineering `[EXTREMA]`

**Acciones (acumulativo):**
- Decompila bundles JS completos y reconstruye lógica de negocio.
- Identifica flujos no documentados y dead code con endpoints ocultos.
- Compara staging vs producción.
- Busca funcionalidad administrativa no protegida.

**Skills de Strix:** `find-security-vulnerabilities-in-code`, `custom/source_aware_sast`, `coordination/source_aware_whitebox`.

---

## Nivel 26 — 🔥 Stress dirigido `[EXTREMA]`

**Acciones (acumulativo):**
- Race conditions concurrentes (10–50 threads).
- Rate limit exhaustion medido y documentado.
- Resource exhaustion controlado con límite de 60 segundos por prueba.
- Compression bombs de prueba (solo para verificar el rechazo).

**Skills de Strix:** `vulnerabilities/race_conditions`, `vulnerabilities/http_request_smuggling`.

---

## Nivel 27 — 🧠 MODO CREATIVO AGRESIVO `[EXTREMA]`

**Acciones (acumulativo + improvisación):**
- **El agente tiene libertad creativa total dentro de las prohibiciones absolutas y del scope.**
- Genera vectores de ataque nuevos combinando contexto específico del target.
- Inventa payloads no estándar basados en la lógica de negocio observada.
- Busca 0-days en la lógica de negocio y en la interacción entre servicios.
- Prueba combinaciones no documentadas de endpoints y parámetros.
- Escala lateralmente dentro del scope (ej. n8n → GitLab → Supabase → app).
- Abusa de features legítimas de formas no previstas por el diseñador.
- Documenta cada técnica nueva como TTP (táctica, técnica, procedimiento) reproducible.
- Propone y ejecuta hipótesis de ataque originales.

**Skills de Strix:** TODAS las disponibles + `coordination/root_agent` + `analysis/source_aware_discovery` + `scan_modes/deep`.

**Requisitos adicionales para nivel 27:**
1. Autorización escrita reforzada del dueño para cada target.
2. Entorno aislado o staging obligatorio (nunca producción con datos reales).
3. `--max-budget` definido y aprobado.
4. Revisión humana de cada acción que podría modificar estado.
5. Logging completo de cada técnica inventada para reproducibilidad.

---

## Referencia rápida de skills por nivel

| Nivel | Skills principales |
|:---:|---|
| 1–3 | `reconnaissance/asset_discovery` |
| 4–6 | `+ tooling/subfinder`, `tooling/katana`, `tooling/httpx`, `information_disclosure`, `source_aware_sast` |
| 7–9 | `+ technologies/supabase`, `browser_security`, `owasp-top-10-testing`, `severity_calibration` |
| 10–12 | `+ vulnerabilities/csrf`, `api-security-testing`, `tooling/nuclei`, `counterevidence` |
| 13–15 | `+ tooling/ffuf`, `vulnerabilities/xss`, `sql_injection`, `ssti`, `web-app-penetration-testing` |
| 16–18 | `+ vulnerabilities/idor`, `bfla`, `race_conditions`, `mass_assignment`, `ssrf` |
| 19–21 | `+ application-security-testing`, `dependency_cve_scanning`, `subdomain_takeover`, `hypothesis` |
| 22–24 | `+ authentication_jwt`, `oauth`, `rce`, `xxe`, `prototype_pollution`, `semantic_confusion` |
| 25–27 | `+ find-security-vulnerabilities-in-code`, `source_aware_whitebox`, `root_agent`, `scan_modes/deep` |
