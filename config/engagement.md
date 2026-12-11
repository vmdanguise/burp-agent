# Reglas de enfrentamiento (Rules of Engagement)

> Plantilla. Completar y mantener actualizada ANTES de cada engagement.
> El agente `ethical-hacker` lee este archivo y no opera si falta informacion clave.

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
