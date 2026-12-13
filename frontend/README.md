# CivicLens frontend

React 19 + TypeScript shell built with Vite 7, React Router and MapLibre GL. `npm ci` installs the exact lockfile. Node 24 is the supported baseline (`>=24 <26`). Commands: `npm run dev`, `npm run typecheck`, `npm run lint`, `npm test`, `npm run build`.

Set the API base and OIDC issuer/client in a local `.env` from `.env.example`. Authentication uses OIDC authorization-code flow with PKCE through `oidc-client-ts`; API calls send bearer token, scoped idempotency key, and frozen `/api/v1` routes. Without identity config, UI states that sign-in is unconfigured. Do not put client secrets in Vite variables. API failures follow RFC 9457 extensions.

The dashboard shows no fabricated metrics. Routes exist for all nine domains and explicitly state when the domain module is not implemented. MapLibre uses a local empty dark style to avoid a paid basemap; licensed geographic sources/layers are added only when supplied by the API. AOI/layer buttons are shell affordances pending the API-backed drawing/layer contracts. Backend and processor services are not required to build or test this shell.
