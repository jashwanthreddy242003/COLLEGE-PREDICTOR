# RankPath

Rank-based TG EAPCET and AP EAPCET college exploration. React, Vite and Tailwind serve the student UI. Django REST Framework performs matching against MySQL. Django admin maintains catalogues, imports, student accounts, enquiries and prediction statistics.

**The seeded demo data is fictional.** For a walkthrough use TG EAPCET, 2026, rank 12000, OC, Female, Local, Round 1. Expect five illustrative programme matches from 2025, or six with ambitious options enabled. Always verify eligibility with the relevant counselling authority.

## Load the researched Telangana catalogue

After migrations on an empty database, run `python backend/manage.py load_research --report database/research-progress.csv` from the repository root or `docker compose exec api python manage.py load_research` in Compose. Use a separate schema for the optional demo. The loader also supports an existing matching catalogue. It commits 15 colleges at a time and preserves existing records. Resolve conflicting values in admin before rerunning.

Open **Explore Colleges** to browse ten sections, filter closing ranks, estimate tuition and compare up to four campuses. Staff can edit **College facts** in Django admin and download an Excel template from **Import CSV / Excel**. Each row records a source and a UTC verification date. Use **absent** only for confirmed absence and **review** for unresolved evidence. Edit the Fee and Cutoff tables for changes to prediction inputs.

[Coverage and gaps](database/research-progress.csv) · [Field evidence](database/college-facts.csv) · [Research notes](docs/research.md)

## Project map

- `frontend/src` contains routes, account forms, college discovery, dashboard, predictions and the JWT API client.
- `backend/core` contains models, migrations, serializers, views, tests, administration and imports. `backend/config` holds environment settings and routes.
- `database` holds CSV templates, demo fixtures, database creation SQL and coverage checks. Migrations own the table definitions.
- [API](docs/api.md) · [Official data import](docs/import.md) · [Cloud setup and deployment](docs/deploy.md) · [Verification](docs/tests.md)

## Run with Docker Compose

Start from the repository root. Copy .env.example to .env on a fresh checkout. Generate three different random values with `python -c "import secrets; print(secrets.token_hex(32))"` and set DJANGO_SECRET_KEY, MYSQL_PASSWORD and MYSQL_ROOT_PASSWORD. Keep .env private. Compose uses its own MySQL volume and ignores host DB port settings. Free ports 5173 and 8000 first.
For direct local HTTP development, set `DEBUG=1` in `.env`. Compose sets it for its development stack; never use that stack for production.

```sh
docker compose up --build -d
docker compose logs api
# Once migrations finish, use seed_demo only in a demo database
docker compose exec api python manage.py seed_demo
docker compose exec api python manage.py createsuperuser
```

Visit [the app](http://127.0.0.1:5173/) or [Django admin](http://127.0.0.1:8000/admin/). Stop with `docker compose down`. The volume retains data. The Compose file is for development.

## Native development

Use Python 3.12, Node 24, MySQL 8 and a dedicated local schema. A database administrator can run database/init.sql and grant the application user rights only on rankpath.*. Grant the test account create/drop and table rights on test_rankpath.* in an isolated development environment. Configure the root .env as above with the actual app credentials and host. On Debian install build-essential, python3-dev, default-libmysqlclient-dev and pkg-config.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
npm ci --prefix frontend
python backend/manage.py migrate
python backend/manage.py seed_demo
python backend/manage.py createsuperuser
python backend/manage.py runserver
```

In a second terminal run `npm run dev --prefix frontend`. Windows PowerShell activation uses `.\.venv\Scripts\Activate.ps1`. If native database extensions are unavailable install `PyMySQL[rsa]>=1.2,<2` in place of mysqlclient and set USE_PYMYSQL=1. This still uses MySQL.

## Verification

```sh
python backend/manage.py test core
python backend/manage.py makemigrations --check --dry-run
npm run build --prefix frontend
```

JWTs are held in page memory. Reloading clears the session. Sign in again to retrieve saved colleges and history. Contact messages are stored in admin under Inquiries. No email provider is required.
