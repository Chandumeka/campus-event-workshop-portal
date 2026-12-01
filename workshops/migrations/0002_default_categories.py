from django.db import migrations

CATEGORIES = [
    ("AI & Machine Learning", "ai-machine-learning", "bi-robot", "#7C4DFF"),
    ("Cybersecurity", "cybersecurity", "bi-shield-lock", "#E5484D"),
    ("Cloud & DevOps", "cloud-devops", "bi-cloud-check", "#2F6BFF"),
    ("Data Engineering", "data-engineering", "bi-database", "#12A594"),
    ("Web & Software", "web-software", "bi-braces", "#F59E0B"),
    ("Research Colloquium", "research-colloquium", "bi-mortarboard", "#D6409F"),
]


def add_categories(apps, schema_editor):
    Category = apps.get_model("workshops", "Category")
    for name, slug, icon, color in CATEGORIES:
        Category.objects.get_or_create(slug=slug, defaults={"name": name, "icon": icon, "color": color})


class Migration(migrations.Migration):
    dependencies = [("workshops", "0001_initial")]
    operations = [migrations.RunPython(add_categories, migrations.RunPython.noop)]
