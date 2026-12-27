# mukaasestudios

Website for Mukaase Studios. The project brief, data model and milestones are in
[CLAUDE.md](CLAUDE.md).

- `api/`: Django + Wagtail backend (admin and JSON API)
- `web/`: Next.js frontend (not started yet)

## Requirements

- Python 3.12 or newer
- Docker Desktop (runs Postgres)

## First-time setup

Run these in PowerShell from the repo root.

```powershell
Copy-Item .env.example .env
docker compose up -d --wait db

cd api
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -c constraints.txt -e ".[dev]"
python manage.py migrate
python manage.py seed_content
python manage.py createsuperuser
```

`seed_content` adds the default site settings, three starter services and the Work
page. It's safe to run again: it never changes content that is already there. Add
`--samples` for two published sample projects to develop with (not for the live site).

## Daily use

```powershell
docker compose up -d --wait db
cd api
.\.venv\Scripts\Activate.ps1
python manage.py runserver
```

- Admin: http://localhost:8000/admin/
- Health check: http://localhost:8000/api/health/

After pulling changes, run `python manage.py migrate` before starting the server, and
copy any new variables from `.env.example` to your `.env`.

Stop Postgres with `docker compose down`. Data is kept in a Docker volume;
`docker compose down -v` deletes it.

## Editing content

In the admin, **Settings > Site settings** holds the tagline, contact details and
social links. **Services** lists what the studio offers: drag the handles to reorder,
and untick *Active* to hide one. Changes are live in the API as soon as you save.

Case studies are in **Pages**, inside the **Work** page: add a project there and drag
the handles to reorder. Projects can be saved as drafts, and only published ones reach
the API. Every image needs a description, which becomes its alt text on the website.

Images can be up to 20 MB and 25 megapixels. Export large mockups with the longest side
at 5,000 pixels or less; the website shows them at up to 1,600. The limit is there
because opening bigger ones takes more memory than a small server has.

**Enquiries** lists what people send through the website. Change the status and add notes
as you follow up. A cross under *Email sent* means the notification email failed, so
check the email settings below.

## API

| Method | Path | Returns |
|---|---|---|
| GET | `/api/health/` | Whether the API can reach its database |
| GET | `/api/v1/site/` | Tagline, contact details and social links; `""` when not set |
| GET | `/api/v1/services/` | Active services in admin order; price is a string, or `null` |
| GET | `/api/v1/projects/` | Published projects in admin order, 12 per page |
| GET | `/api/v1/projects/<slug>/` | One project with its body blocks and SEO text |

The project list accepts `service=<slug>`, `featured=true`, `page` and `page_size` (up
to 50). Images come as alt text plus WebP versions up to 800 and 1600 pixels wide.

`POST /api/v1/inquiries/` receives the "Start a project" form as JSON:

| Field | Value |
|---|---|
| `name`, `message` | Required; the message is 20 to 3,000 characters |
| `email`, `whatsapp` | At least one; local Ghanaian numbers such as 024 123 4567 are fine |
| `company` | Optional |
| `service` | A service `slug`, or empty for "not sure yet" |
| `budget_range` | `under_2000`, `2000_5000`, `5000_15000`, `over_15000`, `not_sure` (default) |
| `timeline` | `asap`, `within_a_month`, `one_to_three_months`, `flexible` (default) |
| `source` | Optional: `instagram`, `tiktok`, `whatsapp`, `referral`, `search`, `other` |
| `contact_time` | Trap for bots: hide it on the form and leave it empty |
| `turnstile_token` | Needed when Turnstile is on |

It answers 201 with a `message`, 400 with a list of problems per field (`contact` when
both `email` and `whatsapp` are missing), or 429 after five enquiries in an hour.

## Refreshing the website

The website keeps ready-made copies of its pages. After a change in the admin, the API
sends a `POST` to `FRONTEND_REVALIDATE_URL`, with the header
`Authorization: Bearer <REVALIDATE_SECRET>` and a body such as `{"tags": ["projects"]}`:

| Tag | Sent when |
|---|---|
| `site` | Site settings are saved |
| `services` | A service is added, edited, reordered or deleted |
| `projects` | A project is published, unpublished, moved, deleted or made private, or a service or image changes |

If that fails, the change is still saved and the problem is in the log. Nothing is sent
while `FRONTEND_REVALIDATE_URL` is empty.

## Tests and linting

Run from `api/` with the virtual environment active and Postgres running.

```powershell
pytest
ruff check .
ruff format --check .
```

The test database is kept between runs to save time, and new migrations are applied
to it automatically. After editing an existing migration, rebuild it with
`pytest --create-db`.

## Updating packages

`api/constraints.txt` lists the exact version of every package, so that your computer
and the live server run the same ones. To update them, run this from `api/`, then the
tests:

```powershell
python -m pip install --upgrade --upgrade-strategy eager -e ".[dev]"
python -m pip freeze --exclude-editable | Set-Content constraints.txt
```

## The production image

`api/Dockerfile` builds what runs on the live server: gunicorn, as a user without
special rights. To try it on your computer, with your local database and images:

```powershell
docker compose --profile api up --build
```

It runs at http://localhost:8080/admin/. Press Ctrl+C to stop it.

When hosted, run `python manage.py migrate` as a separate step before each new version
starts. The server refuses to start with the example secrets from `.env.example`.

The admin blocks an IP address for 15 minutes after 10 wrong passwords. To let someone
back in sooner, delete the counted attempts:

```powershell
python manage.py shell -c "from apps.core.models import FailedLogin; FailedLogin.objects.all().delete()"
```

## Environment variables

Django and Docker Compose both read `.env` at the repo root. Real environment
variables take precedence over the file.

| Variable | Used for |
|---|---|
| `DJANGO_SECRET_KEY` | Django's signing key. Required. |
| `DJANGO_ALLOWED_HOSTS` | Hostnames the API serves, comma-separated. Production only. |
| `WAGTAILADMIN_BASE_URL` | Base URL of the backend, used in admin emails. Required. |
| `CORS_ALLOWED_ORIGINS` | Frontend origins allowed to call the API, comma-separated. |
| `DATABASE_URL` | Postgres connection string for Django. Required. |
| `EMAIL_URL` | Email account. `consolemail://` prints to the terminal; to send, use `smtp+tls://USER:PASSWORD@HOST:587`. Required. |
| `DEFAULT_FROM_EMAIL` | Sender of the emails. Required. |
| `INQUIRY_NOTIFICATION_EMAILS` | Who is told about new enquiries, comma-separated. Required. |
| `IP_HASH_SALT` | Secret used to scramble visitors' IP addresses. Required. |
| `TURNSTILE_SECRET_KEY` | Turns on the Cloudflare Turnstile check. Optional. |
| `TRUSTED_PROXY_COUNT` | Proxies in front of the server; 0 locally. If it's wrong when hosted, all visitors can end up sharing one enquiry limit and one login limit. |
| `FRONTEND_REVALIDATE_URL` | Where the website listens for refresh requests. Empty turns them off. |
| `REVALIDATE_SECRET` | Secret shared with the website. Required with the address above. |
| `MAX_IMAGE_MEGAPIXELS` | Largest image that can be uploaded; 25 fits in 512 MB of memory. Allow 10 MB for each extra megapixel. |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Credentials for the Docker database. Must match `DATABASE_URL`. |
| `POSTGRES_PORT` | Host port for the Docker database. Defaults to 5433, so it doesn't clash with a Postgres installed on 5432. |

These are for production only:

| Variable | Used for |
|---|---|
| `MEDIA_BUCKET` | S3-compatible bucket for uploaded files. Without it they are lost on the next deploy. |
| `MEDIA_ENDPOINT_URL`, `MEDIA_ACCESS_KEY_ID`, `MEDIA_SECRET_ACCESS_KEY` | The bucket's address and keys. Required with a bucket. |
| `MEDIA_DOMAIN` | The bucket's public domain, without `https://`. Required with a bucket. |
| `MEDIA_REGION` | `auto` (default) suits Cloudflare R2. |
| `DJANGO_HSTS_SECONDS` | How long browsers insist on HTTPS. 3600 by default; raise it to 31536000 once the live site has worked for a while. |
| `WEB_WORKERS` | Copies of the app to run at once, 1 by default. Each needs its own memory. |
| `PORT` | Port to listen on, 8000 by default. Most hosts set it. |
| `DJANGO_HTTPS` | `off` runs the production image without HTTPS, on your own computer only. |

`manage.py` and `pytest` use `config.settings.dev`; the WSGI app uses
`config.settings.prod`. Set `DJANGO_SETTINGS_MODULE` to override either.
