# Deploying to PythonAnywhere (step by step)

Replace `YOURNAME` with your PythonAnywhere username everywhere below. The free plan is enough.

## 0. Before you start — push to GitHub (from Windows)

```powershell
cd path\to\workshop_portal
git init
git add .
git commit -m "Initial commit"      # or run .\git_commit_plan.ps1 for 11 incremental commits
git branch -M main
git remote add origin https://github.com/YOUR-GITHUB-USER/workshop_portal.git
git push -u origin main
```

Check on GitHub that `.env`, `db.sqlite3` and `media/` are **not** there.

## 1. Clone the project

PythonAnywhere → **Consoles → Bash**:

```bash
cd ~
git clone https://github.com/YOUR-GITHUB-USER/workshop_portal.git
cd workshop_portal
```

## 2. Create the virtual environment

Pick a Python version available on your account (3.10 or newer; Django 5.2 needs 3.10+):

```bash
mkvirtualenv --python=/usr/bin/python3.12 portalenv
pip install -r requirements.txt
```

(Use `python3.10` / `python3.11` / `python3.13` if 3.12 is not offered. If you chose MySQL, install `requirements-production.txt` instead.)

## 3. Create the `.env` file on the server

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(60))"
```

Create the file:

```bash
nano .env
```

```ini
DEBUG=False
SECRET_KEY=PASTE_THE_GENERATED_KEY_HERE
ALLOWED_HOSTS=YOURNAME.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://YOURNAME.pythonanywhere.com
TIME_ZONE=Asia/Kolkata
```

Save with `Ctrl+O`, `Enter`, `Ctrl+X`. The settings file reads this automatically.

### Optional: MySQL instead of SQLite

PythonAnywhere → **Databases** tab → set a MySQL password → create a database (named `YOURNAME$workshops`). Add to `.env`:

```ini
DB_ENGINE=mysql
DB_NAME=YOURNAME$workshops
DB_USER=YOURNAME
DB_PASSWORD=your-mysql-password
DB_HOST=YOURNAME.mysql.pythonanywhere-services.com
```

Then `pip install mysqlclient`. If you skip this section, SQLite is used and works fine.

## 4. Prepare the database and static files

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_workshops        # optional demo data
python manage.py collectstatic --noinput
python manage.py check --deploy
```

Expected: `migrate` ends with `OK` lines; `collectstatic` prints `129 static files copied`; `check --deploy` shows at most the HSTS/SSL-redirect notes.

## 5. Create the web app

**Web** tab → **Add a new web app** → *Next* → **Manual configuration** → choose the **same Python version** as your virtualenv → *Next*.

On the web app page set:

| Setting | Value |
|---|---|
| Source code | `/home/YOURNAME/workshop_portal` |
| Working directory | `/home/YOURNAME/workshop_portal` |
| Virtualenv | `/home/YOURNAME/.virtualenvs/portalenv` |

## 6. Edit the WSGI file

Click the WSGI configuration file link (`/var/www/YOURNAME_pythonanywhere_com_wsgi.py`), delete everything and paste:

```python
import os
import sys

path = "/home/YOURNAME/workshop_portal"
if path not in sys.path:
    sys.path.insert(0, path)

os.environ["DJANGO_SETTINGS_MODULE"] = "workshop_portal.settings"

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Save.

## 7. Static and media mappings

On the **Web** tab → **Static files** section add:

| URL | Directory |
|---|---|
| `/static/` | `/home/YOURNAME/workshop_portal/staticfiles` |
| `/media/` | `/home/YOURNAME/workshop_portal/media` |

(Profile photos are saved in `media/`; it is created automatically on first upload.)

## 8. HTTPS and reload

On the Web tab turn **Force HTTPS** on, then click the green **Reload** button.

## 9. Test the live site

Open `https://YOURNAME.pythonanywhere.com` and check:

1. Home page loads with styling and animation (static files work).
2. Sign up with a profile photo; it appears in the navbar (media works).
3. Log in/out, edit profile, replace photo.
4. Create, edit and delete a workshop.
5. Submit a proposal; log in as a coordinator and review it.
6. `/workshops/?page=2` shows the next five workshops.
7. `/not-a-page/` shows the custom 404.

Put the URL in `README.md` and push the change.

## Updating after code changes

```bash
cd ~/workshop_portal && git pull
workon portalenv
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Then press **Reload** on the Web tab.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Something went wrong" page | Web tab → **Error log** shows the traceback |
| `DisallowedHost` | `ALLOWED_HOSTS` in `.env` must exactly match your domain, no `https://` |
| `ImproperlyConfigured: SECRET_KEY` | `.env` is missing or not in `/home/YOURNAME/workshop_portal/` |
| No CSS / images | Check the `/static/` mapping path and re-run `collectstatic` |
| Profile photos 404 | Check the `/media/` mapping |
| CSRF verification failed | Set `CSRF_TRUSTED_ORIGINS=https://YOURNAME.pythonanywhere.com` and reload |
| `ModuleNotFoundError` | Virtualenv path on the Web tab is wrong or packages not installed |
| MySQL access denied | Re-check `DB_*` values and that the database name has the `YOURNAME$` prefix |
