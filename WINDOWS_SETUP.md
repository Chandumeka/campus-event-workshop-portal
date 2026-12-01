# Quick start on Windows (PowerShell)

1. Install Python 3.10+ from python.org (tick **Add python.exe to PATH**) and Git for Windows.
2. Unzip the project, then in PowerShell:

```powershell
cd C:\path\to\workshop_portal
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_workshops
python manage.py createsuperuser
python manage.py runserver
```

Expected end of the last command:

```
Starting development server at http://127.0.0.1:8000/
Quit the server with CTRL-BREAK.
```

3. Visit http://127.0.0.1:8000/ and log in as `coordinator` / `Coord@12345` or `student` / `Student@12345`.
4. Run the tests: `python manage.py test` (expect `Ran 86 tests ... OK`).

Common errors:

| Error | Fix |
|---|---|
| `running scripts is disabled` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `'python' is not recognized` | Reinstall Python with PATH ticked, or use `py -m venv venv` |
| `ImproperlyConfigured: SECRET_KEY` | You skipped `Copy-Item .env.example .env` |
| Page has no styling | Needs internet for Bootstrap/fonts CDN; the local `main.css` still loads |
