# Reglas de enfrentamiento (Rules of Engagement)

> Plantilla. Completar y mantener actualizada ANTES de cada engagement.
> El agente `ethical-hacker` lee este archivo y no opera si falta informacion clave.
> Hay DOS engagements activos en este repo. Cada uno tiene su propia seccion.

---

# Engagement activo: ayi.group  `[ACTIVO-AUTORIZADO]`

> Engagement de pentest COMPLETO (incluye pruebas agresivas no destructivas).

## Autorizacion

- **Activo / dueno:** `ayi.group` — el usuario declara ser el dueno del activo y
  tener potestad plena para testearlo.
- **Referencia de autorizacion escrita:** "Autorizacion verbal del dueno registrada en
  sesion OpenCode 2026-12-11 (orquestador puppeteer)".
- **Autorizado por:** el usuario, en su rol de dueno del activo.
- **Fecha de autorizacion:** 2026-12-11 (via conversacion OpenCode).

## Scope

- **Targets en scope:** ver `config/allowlist.txt`.
  - `ayi.group`
  - `*.ayi.group` (TODOS los subdominios)
- **Explicitamente FUERA de scope:** cualquier host que NO termine en `ayi.group`.
  Si crt.sh / subfinder / DNS devuelven hosts de terceros, se listan aparte como
  "fuera de scope" y NO se tocan.
- **Ventana de tiempo:** 2026-12-11 en adelante, sin restriccion horaria.

## Nivel autorizado

- Pentest **COMPLETO**, incluyendo pruebas **AGRESIVAS no destructivas**:
  - Fuzzing intensivo (ffuf/gobuster), escaneo intensivo.
  - `nuclei` a mayor tasa.
  - Enumeracion de subdominios, fingerprint, mapeo de superficie.

## Metodos permitidos

- Recon activo (DNS, subdominios, fingerprint, headers, tecnologias, TLS).
- Mapeo de superficie (site map, spidering, robots/sitemap/security.txt, recursos JS).
- Fuzzing / escaneo **intensivo** (agresivo pero NO destructivo).
- `nuclei` a mayor tasa.
- Pruebas activas con **payloads de prueba de concepto no destructivos**
  (inyeccion, control de acceso, misconfig, headers).

## Metodos PROHIBIDOS (no negociables)

- DoS / stress / flooding / single-packet race agresivo.
- Borrado, modificacion o exfiltracion real de datos reales.
- Fuerza bruta agresiva de credenciales reales.
- Persistencia, backdoors, pivoting fuera de `*.ayi.group`.
- Ingenieria social / phishing.
- "Agresivo" = fuzzing/escaneo intensivo, **NO** destructivo.

## Datos sensibles

- No tocar datos personales reales. Si aparecen en una response, enmascarar en la
  evidencia y NO exfiltrar.

## Contacto de emergencia

- El dueno del activo (el usuario), via orquestador OpenCode.

---

# Engagement: cidi.cba.gov.ar  `[PASIVO]`

## Autorizacion

- **Activo / dueno:** Gobierno de Cordoba — portal CiDi (declarado autorizado por el usuario).
- **Referencia de autorizacion escrita:** _<completar: SoW / email / ticket>_
- **Autorizado por:** _<nombre y rol de quien autoriza>_
- **Fecha de autorizacion:** _<YYYY-MM-DD>_

## Scope

- **Targets en scope:** ver `config/allowlist.txt`.
  - `cidi.cba.gov.ar` (portal publico: https://cidi.cba.gov.ar/portal-publico/)
- **Explicitamente FUERA de scope:** cualquier host no listado en la allowlist;
  subdominios internos; APIs de terceros; infraestructura de red subyacente.
- **Ventana de tiempo:** _<inicio>_ a _<fin>_ (con timezone).

## Metodos permitidos

- Recon pasivo (fingerprint, headers, endpoints, tecnologias).
- Mapeo de superficie (site map, spidering controlado).
- Pruebas activas con **payloads de prueba de concepto no destructivos**
  (inyeccion, control de acceso, misconfig, headers).

## Metodos PROHIBIDOS (no negociables)

- DoS / stress / flooding / single-packet race agresivo.
- Borrado, modificacion o exfiltracion real de datos.
- Fuerza bruta agresiva de credenciales de produccion.
- Persistencia, backdoors, pivoting fuera de scope.
- Ingenieria social / phishing.

## Datos sensibles

- No tocar datos personales reales de ciudadanos. Si aparecen en una response,
  enmascarar en la evidencia y NO exfiltrar.

## Contacto de emergencia

- _<a quien avisar si algo se rompe o se detecta un incidente>_
