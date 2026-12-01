# Creates the 11 incremental commits. Run once from the project folder, AFTER 'git init'.
# Make sure git knows who you are first:
#   git config user.name "Your Name"; git config user.email "you@example.com"

git add manage.py workshop_portal/__init__.py workshop_portal/settings.py workshop_portal/urls.py workshop_portal/wsgi.py workshop_portal/asgi.py requirements.txt requirements-production.txt .gitignore .env.example
git commit -m "Initial Django project setup"

git add accounts/models.py accounts/apps.py accounts/signals.py accounts/migrations accounts/__init__.py workshops/__init__.py workshops/apps.py workshops/models.py workshops/migrations proposals/__init__.py proposals/apps.py proposals/models.py proposals/migrations
git commit -m "Add workshop, proposal and profile models"

git add accounts/forms.py accounts/views.py accounts/urls.py accounts/backends.py accounts/validators.py accounts/permissions.py accounts/context_processors.py accounts/admin.py templates/accounts
git commit -m "Implement authentication and profile management"

git add workshops/forms.py workshops/views.py workshops/urls.py workshops/admin.py templates/workshops
git commit -m "Add workshop CRUD"

git add proposals/forms.py proposals/views.py proposals/urls.py proposals/admin.py templates/proposals
git commit -m "Implement workshop proposals"

git add workshop_portal/mixins.py templates/includes/_field.html templates/includes/_form_errors.html
git commit -m "Add client and server form validation"

git add templates/includes/_pagination.html
git commit -m "Implement pagination (5 per page)"

git add templates/base.html templates/dashboard_base.html templates/home.html templates/about.html templates/dashboard templates/404.html templates/403.html templates/500.html templates/includes static/css
git commit -m "Create responsive frontend"

git add static/js
git commit -m "Add animations and UI enhancements"

git add workshop_portal/testing.py accounts/tests.py workshops/tests.py proposals/tests.py
git commit -m "Add tests and security improvements"

git add .
git commit -m "Configure production deployment and documentation"

git branch -M main