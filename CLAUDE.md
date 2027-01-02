# Mukaase Studios website: project brief for Claude

Read this whole file before writing any code. It is the source of truth for the
project. When something here is unclear or seems wrong, ask before guessing.

## 1. What we're building

Mukaase Studios is a creative studio in Ghana offering **graphic design, brand
identity, motion graphics and web development**. "Mukaase" means *kitchen* in Akan: the place
where raw ingredients become a finished meal. The kitchen is a metaphor only;
the studio is not a food business, and nothing should look like a restaurant.

The website is the studio's portfolio and its main way to win clients. Because
the studio sells web development, the site itself is proof of that skill: it
must be fast, accessible, well-structured and cleanly coded.

Tagline: **Allow, let us cook.**

## 2. How we work

- We build **systematically, backend first**, one milestone at a time (section 9).
- Finish a milestone completely, including tests, before starting the next.
- At the end of each milestone, summarise what was built, how to run it and
  what's next, then stop and wait for the go-ahead.
- Do not start the frontend until the backend milestones are done and the
  owner asks for it.
- Ask before adding any dependency not listed in section 4.
- The owner, Stephen, will most likely develop on Windows. Give commands that
  work in PowerShell, and run Postgres through Docker rather than a local
  install. Confirm with him if a step depends on the OS.
- Keep secrets out of the repo. Everything configurable goes in environment
  variables, documented in `.env.example`.

## 3. Architecture

```
Visitors (mostly mobile; arrive from Instagram, TikTok, WhatsApp)
        │ HTTPS
        ▼
Frontend: Next.js (App Router) + Tailwind + TypeScript, on Vercel
  - pages built statically, refreshed on publish (ISR / on-demand revalidation)
        │ JSON over HTTPS (read content at build; POST the brief form)
        ▼
Backend: Django + Wagtail (admin/CMS) + Django REST Framework, in Docker
  - hosted on Render or Railway
        │ Django ORM
        ▼
PostgreSQL (managed: Neon, Supabase or Render)

Side services:
  - Media: S3-compatible bucket via django-storages (Neon for now; add a CDN by launch)
  - Video: embedded from YouTube / Vimeo / Mux (never self-hosted)
  - Alerts: email on every new enquiry (Resend or any SMTP), with a WhatsApp reply link
```

Key principle: the frontend is statically built, so the public site stays fast
and online even if a free-tier backend sleeps. Only the enquiry form needs the
API live.

Why Django + Wagtail rather than FastAPI: Wagtail gives a ready-made admin, so
the owner can publish case studies without code. Django is also what the owner
already knows.

## 4. Tech stack

Backend (build now):
- Python 3.12+
- Django (latest LTS that the current Wagtail release supports)
- Wagtail (admin/CMS, images, StreamField, site settings)
- Django REST Framework (public JSON API)
- psycopg (Postgres driver)
- django-environ (settings from env vars)
- django-cors-headers
- django-storages + boto3 (S3-compatible media in production)
- gunicorn + whitenoise (production serving of the API and admin static files)
- Dev/test: pytest, pytest-django, factory-boy, ruff (lint + format)

Frontend (later): Next.js (App Router), TypeScript, Tailwind CSS.

Database: PostgreSQL in every environment, including tests (via Docker). No SQLite.

## 5. Repository layout

Monorepo:

```
mukaase-website/
├─ CLAUDE.md                 # this file
├─ README.md                 # setup and run instructions
├─ docker-compose.yml        # postgres (+ api service for local parity)
├─ .env.example
├─ api/                      # Django + Wagtail project
│  ├─ manage.py
│  ├─ pyproject.toml         # deps + ruff + pytest config
│  ├─ Dockerfile
│  ├─ config/
│  │  ├─ settings/
│  │  │  ├─ base.py
│  │  │  ├─ dev.py
│  │  │  └─ prod.py
│  │  ├─ urls.py
│  │  └─ wsgi.py
│  └─ apps/
│     ├─ core/               # site settings, health check, shared utils
│     ├─ services/           # Service snippet + API
│     ├─ work/               # WorkIndexPage, ProjectPage + API
│     ├─ inquiries/          # Inquiry model, POST endpoint, notifications
│     └─ testimonials/       # phase 2
└─ web/                      # Next.js app (later)
```

## 6. Data model

Currency is Ghana cedis (GHS). All models get `created_at` / `updated_at` where useful.

### core.SiteSettings (Wagtail `BaseSiteSetting`)
- `tagline` (default "Allow, let us cook.")
- `whatsapp_number` (international format without +, e.g. 233241234567)
- `email`
- `instagram_url`, `tiktok_url`, `x_url`, `snapchat_url`, `youtube_url`,
  `pinterest_url`, `behance_url`, `linkedin_url` (optional)

### services.Service (Wagtail snippet, orderable)
- `name`, `slug` (unique)
- `short_description` (≤160 chars, for cards)
- `description` (rich text)
- `deliverables` (list of short strings; StreamField or JSON list)
- `starting_price_ghs` (Decimal, nullable; shown as "from GHS …")
- `sort_order`, `is_active`

Seed: Graphic design, Brand identity, Motion graphics, Web development.

### core.StudioImage (custom Wagtail image model)
- Wagtail's own image fields, with `description` required: it is the alt text in the API
- Uploads up to 20 MB and 25 megapixels; more would not fit in 512 MB of server memory

### work.WorkIndexPage → work.ProjectPage (Wagtail pages)
ProjectPage fields:
- `title`, `slug` (from Wagtail)
- `client_name`, `year`
- `services` (M2M to Service)
- `summary` (≤200 chars, for cards and meta descriptions)
- `cover_image` (Wagtail image, required)
- `body` StreamField with blocks: `heading`, `rich_text`, `image` (with caption),
  `gallery` (list of images), `video_embed` (YouTube, Vimeo or Mux URL + title), `quote` (text + attribution),
  `stat` (label + value)
- `live_url` (optional, for websites)
- `featured` (bool)
- Order: Wagtail's own page order, set by dragging (no `sort_order` field)
- SEO: Wagtail's `seo_title` and `search_description`

### inquiries.Inquiry (plain Django model, viewable in Wagtail admin)
- `name` (required)
- `email` (optional) and `whatsapp` (optional): **at least one required**. WhatsApp
  numbers are accepted as people type them and saved as digits with the country code
- `company` (optional)
- `service` (FK to Service, nullable; "Not sure yet" allowed). A service with enquiries
  can be hidden but not deleted
- `budget_range` choices: under 2,000 / 2,000–5,000 / 5,000–15,000 / 15,000+ GHS / not sure
- `timeline` choices: ASAP / within a month / 1–3 months / flexible
- `message` (required, 20–3,000 chars)
- `source` (optional: instagram, tiktok, whatsapp, referral, search, other)
- `status` choices: new, contacted, quoted, won, lost (default new)
- `internal_notes` (admin only)
- `email_sent` (whether the notification email went out)
- `ip_hash` (SHA-256 of IP + secret salt; never store raw IPs), `user_agent`
- `created_at`

Admin: list view with filters by status, service and date, newest first.

### testimonials.Testimonial (phase 2, Wagtail snippet)
- `client_name`, `role_company`, `quote`, `project` (optional link to ProjectPage), `is_published`

## 7. Public API (Django REST Framework)

Base path: `/api/v1/`. JSON only, read-only except the enquiry POST.
Responses use stable, explicit serializers (don't expose Wagtail internals).
Image fields return absolute URLs plus width, height and alt text, with at
least two renditions (e.g. 800w and 1600w) for responsive images.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health/` | Health check (DB reachable) |
| GET | `/api/live/` | API running, without using the database (Render's health check) |
| GET | `/api/v1/site/` | Site settings (tagline, contacts, socials) |
| GET | `/api/v1/services/` | Active services, ordered |
| GET | `/api/v1/projects/` | Published projects; filters `?service=<slug>&featured=true`; paginated |
| GET | `/api/v1/projects/<slug>/` | One project with full body blocks |
| POST | `/api/v1/inquiries/` | Submit the "Start a project" brief |
| GET | `/api/v1/testimonials/` | Phase 2 |

Enquiry POST rules:
- Validate as in section 6; return clear field errors (400) in a consistent shape.
- Spam protection: hidden honeypot field (if filled, return the normal 201 response but save nothing),
  DRF throttling (5 saved enquiries per hour per IP; failed attempts don't count), and an
  optional Cloudflare Turnstile check, switched on by env var. If Turnstile itself is
  down, enquiries are accepted.
- The form must post straight from the visitor's browser, not through a Next.js server
  action. Otherwise every visitor shares one IP address, and so one limit.
- On success: save, then send a notification email to the studio with all
  fields and a ready-to-tap reply link `https://wa.me/<number>?text=...` when a
  WhatsApp number was given. Email failure must not lose the enquiry (log it).
- Return 201 with a short confirmation message.

CORS: allow only the frontend origins listed in env (`CORS_ALLOWED_ORIGINS`).

## 8. Publishing and revalidation

When a ProjectPage, Service or SiteSettings is published or changed, the
backend POSTs to the frontend's revalidation endpoint
(`FRONTEND_REVALIDATE_URL`) with a shared secret (`REVALIDATE_SECRET`, sent as
`Authorization: Bearer …`) and the affected tags, e.g. `{"tags": ["projects"]}`.
The tags are `site`, `services` and `projects`; the frontend must tag its API requests
with them. A service or image change also refreshes `projects`. Failures are logged,
never block publishing. It is off while `FRONTEND_REVALIDATE_URL` is empty, and covered
by tests using a mocked HTTP call.

## 9. Milestones (backend first)

Each milestone ends with passing tests (`pytest`), clean `ruff check` and
`ruff format --check`, and updated README instructions.

**B1. Scaffold and configuration**
- Monorepo layout, `docker-compose.yml` with Postgres, `.env.example`
- Django + Wagtail project in `api/` with split settings (base/dev/prod) read from env
- `apps/core` with `/api/health/`
- pytest + ruff configured; one passing test for health
- Done when: `docker compose up -d db`, migrate, runserver and the Wagtail admin all work

**B2. Site settings and services**
- SiteSettings and Service snippet, admin ordering
- `GET /api/v1/site/` and `GET /api/v1/services/`
- Management command `seed_content` adding the four services and default settings
- Tests for serializers, ordering and inactive filtering

**B3. Work (case studies)**
- WorkIndexPage and ProjectPage with the StreamField blocks
- Image renditions in API output
- `GET /api/v1/projects/` (filters, pagination) and `/projects/<slug>/`
- Extend `seed_content` with the Work page, and with two placeholder projects (clearly
  marked as samples) only when run with `--samples`, so they never reach the live site
- Tests for filters, unpublished pages hidden, block serialization

**B4. Enquiries**
- Inquiry model, admin view (filters, status workflow)
- `POST /api/v1/inquiries/` with validation, honeypot, throttling, optional Turnstile
- Notification email with WhatsApp reply link; console email backend in dev
- Tests: valid submission, each validation rule, honeypot, throttle, email sent, email failure still saves

**B5. Media, revalidation and hardening**
- django-storages for S3-compatible media in prod (local filesystem in dev)
- Revalidation webhook on publish (behind env flag)
- Production settings: security headers, HTTPS, allowed hosts, whitenoise, logging
- Dockerfile for the API (gunicorn), tested locally with compose
- Exact package versions in `api/constraints.txt`; migrations run as a separate step
- Limits: 10 wrong admin passwords per 15 minutes per IP, API requests up to 100 KB

**B6. Deploy the backend**
- Deploy the API to Render with managed Postgres, set up by `render.yaml`. It starts on
  free plans (Render + Neon, no domain needed) and must be upgraded before launch: a
  sleeping server can lose enquiries. The steps are in the README
- GitHub Actions runs the tests on every push; Render deploys `main` only if they pass
- Run migrations and `seed_content`, create the admin user
- Document the deploy steps and every env var in README

Frontend milestones (only when asked): F1 Next.js + Tailwind setup with brand
tokens and the local Mukaase Display font; F2 layout, Home and Services; F3 Work
list and project pages; F4 About and Start a project form wired to the API;
F5 SEO, Open Graph images, analytics, revalidation route, launch on Vercel.

## 10. Frontend reference (for later)

Pages: Home (logo animation, tagline, services, three featured projects, call
to action), Work (all case studies, filter by service), Work/[slug] (problem,
process, result, gallery), Services (with "from" prices), About (the Mukaase
story), Start a project (brief form + WhatsApp button). Later: Journal, client portal.

Brand tokens:

| Token | Value | Use |
|---|---|---|
| `ink` / background | `#0F0F0F` | Main background (dark-first site) |
| `accent` | `#FF4200` | Logo, buttons, links, key words, full stops in headlines |
| `cream` | `#F3E6D0` | Text on dark backgrounds |
| `panel` | `#1C1C1C` | Cards, panels |
| `muted` | `#8C857E` | Captions, borders |

- Display font: **Mukaase Display** (the studio's own font, OTF/TTF, self-hosted
  via `next/font/local`). Typing "aa" produces the stretched-a ligature used in
  the logo, so "Mukaase" renders correctly automatically. Keep `font-feature-settings: "liga"` on.
- Body font: **DM Sans**.
- Logo: a plain stretched lowercase "a" (one long a standing for the double a
  in "mukaase"), orange on near-black.
- Voice: warm, confident, plain English with Ghanaian warmth; kitchen words
  used sparingly ("On the menu" for services, "Served" for finished work,
  "In the kitchen" for behind the scenes).

## 11. Phase 2 and 3 (not now)

- Phase 2: journal/blog, testimonials, service packages with deposits via Paystack.
- Phase 3: client portal (project status, file delivery, invoices).

Design the models so these can be added without rewrites, but don't build them yet.

## 12. Out of scope for now

User accounts for visitors, e-commerce, multi-language, self-hosted video,
and any AI features.
