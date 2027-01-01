# Cloud setup and release

## Codex development environment

Use a Linux workspace with Python 3.12 and Node 24. Run the native install commands in README during environment setup while package registries are available. Set the variables in .env.example through the environment's secret settings. Provide an isolated MySQL 8 service with a writable test database. Where Docker is available use the development Compose stack instead. Keep DEBUG=1 only in a private workspace.

Run migrations, the test suite and frontend build from README. For an authenticated development preview, forward Vite on port 5173 to the preview host. Set ALLOWED_HOSTS to its exact host and localhost. Configure Vite's __VITE_ADDITIONAL_SERVER_ALLOWED_HOSTS for that hostname. Use a private tunnel. Do not expose Django debug pages publicly. If no MySQL service is available, run frontend checks and use the GitHub workflow for database tests. The app has no SQLite fallback.

## Deployment checklist
DEBUG defaults to off. Set `DEBUG=1` only for local development; `docker-compose.yml` is a development stack, not a production configuration.

1. Use a private managed MySQL service with encrypted connections, backups and restore testing. Apply migrations with a release account and use a restricted runtime account. Configure database TLS at the service or via a private authenticated database proxy.
2. Build the backend from the repo root with `docker build -f backend/Dockerfile -t rankpath-api .`. Provide secrets at runtime. Run `python manage.py migrate --noinput` once in a release job. The image starts Waitress on port 8000 and collects static assets for WhiteNoise.
3. Set DEBUG=0, a fresh DJANGO_SECRET_KEY, exact ALLOWED_HOSTS and an empty CORS_ORIGINS for same-origin hosting. Terminate HTTPS at a trusted proxy and set TRUST_PROXY=1 only when the proxy overwrites X-Forwarded-Proto and blocks direct access. Enable HSTS_SUBDOMAINS and HSTS_PRELOAD only after verifying all subdomains support permanent HTTPS and approving preload. Run `python manage.py check --deploy`.
4. Build with `npm ci --prefix frontend && npm run build --prefix frontend`. Serve frontend/dist on the same HTTPS origin. Route /api/, /admin/ and /static/ to Waitress with the original Host header. Send other unknown frontend paths to index.html. Disable caching of private API responses. Limit admin access and throttle login, registration, contact and upload requests at the proxy across all workers.
5. Create the first superuser interactively with `python manage.py createsuperuser`. Grant staff only the model permissions they need. Import verified data per import.md. Define retention and deletion procedures for profiles, contacts and history. Schedule `python manage.py flushexpiredtokens` daily. Monitor errors, database latency and request volume.
6. Verify login, token rotation, search, data sources, matching and rollback in staging before routing traffic. Use release-specific dependency locks and scan the built images before promotion.
