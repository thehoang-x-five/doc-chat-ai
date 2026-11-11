# Retired Frontend Configuration

The legacy application's source, assets, dependencies and build configuration
were removed on 2026-11-09. The only application is now this `fe/` tree.

At the owner's explicit request, the remaining `frontend/.env` and its example
were moved byte-for-byte to `fe/.env` and `fe/.env.example`. All legacy ignore
rules were already present in `fe/.gitignore`; that file was not overwritten.
This notice was moved rather than overwriting `fe/README.md`. The `frontend/`
directory has been removed completely.

Vite local development/build can load `fe/.env`. It contains browser-public
configuration, not provider secrets. Docker excludes `.env` from its build
context and uses the same-origin API proxy by default. Do not copy credentials
into the browser bundle or silently change the owner's environment tracking.

Run from the repository root:

```powershell
npm --prefix fe test
npm --prefix fe run test:parity
docker compose up -d --build --no-deps frontend
```

The Compose service is still named `frontend` for compatibility, but builds
`fe/Dockerfile.production` and serves port 5173. Vite development uses 5174.
Legacy code is available through the pinned Git baseline in `fe/scripts/`;
do not restore a second active UI tree to develop the Agent plan.
