# Campus Event & Workshop Portal

A full-stack Django application for the **Postgraduate Computer Science Department**. Students create accounts and profiles, visitors browse upcoming workshops, participants submit validated workshop proposals, and coordinators manage the confirmed schedule.

**Live site:** `https://YOUR-USERNAME.pythonanywhere.com` *(replace after deployment — see [DEPLOYMENT.md](DEPLOYMENT.md))*

## Features

| Area | What is included |
|---|---|
| Authentication | Sign up (full name, username, email, password + confirmation, profile photo), log in with **username or email**, secure POST-only logout, hashed passwords |
| Profiles | View/edit profile, upload and **replace** photo (old file deleted from disk), initials avatar fallback |
| Image validation | JPG/JPEG/PNG/WEBP only, real content check with Pillow, 2 MB limit, clear errors (client and server) |
| Workshops (CRUD) | Create, list, detail, edit, delete (with confirmation page), upcoming/past filters, search, category filter |
| Seat registration | Reserve/cancel a seat; seat limits enforced inside a database transaction |
| Proposals | Separate model from workshops; validated submission; coordinator review (approve/reject with notes); "create workshop from proposal" prefill |
| Pagination | Django `Paginator`, exactly **5 workshops per page**, Previous/Next/numbered pages, safe handling of invalid, zero, negative and out-of-range page numbers, empty lists |
| Dashboard | Sidebar layout, animated live statistic cards, recent activity feed, workshop and proposal management tables, profile section, mobile off-canvas menu |
| Validation | HTML5 + JavaScript on the client **and** independent Django form/model validation, plus database `CHECK` constraints |
| Security | CSRF on every POST form, permission checks (owner / coordinator), env-based secrets, `DEBUG=False` in production, secure cookies |
| UI | Navy / electric-blue / violet design, animated hero, scroll reveals, counters, countdown, reduced-motion support, fully responsive, custom 404/403/500 pages |

### Roles

* **Visitor** – browse workshops, view details.
* **Student (any signed-in user)** – register for seats, create workshops, edit/delete **their own** workshops, submit proposals.
* **Coordinator** – member of the `Coordinators` group (or staff/superuser). Edits/deletes any workshop, reviews proposals, sees portal-wide dashboard numbers.

To make someone a coordinator: Django admin → Users → choose the user → add to group **Coordinators**.

## Technology stack

Python 3.10+ · Django 5.2 · Django ORM · SQLite (local) / MySQL (PythonAnywhere, optional) · Pillow · python-dotenv · HTML5 · CSS3 · JavaScript · Bootstrap 5 + Bootstrap Icons (CDN).

## Project structure

```
workshop_portal/          project package (settings, urls, wsgi, form mixin)
accounts/                 signup, login, profile, image validator, roles
workshops/                workshops, categories, registrations, dashboard, seed command
proposals/                workshop proposals + coordinator review
templates/                base.html, dashboard_base.html, includes/, per-app pages
static/css/main.css       design system and animations
static/js/main.js         reveal, counters, countdown, validation, loading states
```

## Installation (Windows PowerShell)

```powershell
cd path\to\workshop_portal
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_workshops
python manage.py createsuperuser
python manage.py runserver
```

If PowerShell blocks activation: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again.

Open <http://127.0.0.1:8000/>.

## Database setup

* **Local:** SQLite file `db.sqlite3` is created by `python manage.py migrate`. Nothing else to configure.
* **Default data:** `migrate` creates the six workshop categories and the `Coordinators` group automatically, so the app works with no demo data.
* **Demo data (optional):** `python manage.py seed_workshops` adds 16 workshops (past and upcoming), registrations and proposals, plus these accounts:

  | Role | Username | Password |
  |---|---|---|
  | Coordinator | `coordinator` | `Coord@12345` |
  | Student | `student` | `Student@12345` |

  Change or delete these accounts before a public demo. Use `--reset` to rebuild the demo workshops.
* **Production (optional MySQL):** set `DB_ENGINE=mysql` and the `DB_*` variables (see `.env.example`) and install `requirements-production.txt`.

## Testing

```powershell
python manage.py test
```

86 automated tests cover models, forms, views, permissions, image validation, pagination edge cases, registrations, proposals and the seed command.

Manual checklist: sign up with a photo → log out → log in with email → replace photo → create a workshop → edit → delete (confirmation page) → submit a proposal → log in as coordinator and approve it → open `/workshops/?page=999` and `?page=abc`.

## Screenshots

Add your own screenshots to `docs/screenshots/` and reference them here:

```
![Home](docs/screenshots/home.png)
![Workshops](docs/screenshots/workshops.png)
![Dashboard](docs/screenshots/dashboard.png)
```

## Deployment

Full step-by-step PythonAnywhere guide: [DEPLOYMENT.md](DEPLOYMENT.md).

## Security notes

Secrets live only in `.env` / environment variables (git-ignored). Never commit `.env`, `db.sqlite3` or `media/`.
