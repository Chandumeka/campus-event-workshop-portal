"""Creates demonstration data: users, workshops, registrations and proposals.

    python manage.py seed_workshops
    python manage.py seed_workshops --reset     (remove previous demo data first)

The application does NOT depend on this data; it only makes demos easier.
"""
from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.utils import timezone

from proposals.models import Proposal
from workshops.models import Category, Registration, Workshop

User = get_user_model()

# (title, speaker, speaker role, category slug, day offset, start, end, venue, seats, description)
WORKSHOPS = [
    ("Building REST APIs with Django REST Framework", "Dr. Ananya Rao", "Associate Professor, Software Engineering", "web-software", 3, (10, 0), (13, 0), "Lab 3, CS Block", 30,
     "A hands-on session covering serializers, viewsets, authentication and testing of production-grade REST APIs."),
    ("Introduction to Large Language Models", "Prof. Vikram Menon", "Head, Applied AI Lab", "ai-machine-learning", 5, (14, 0), (17, 0), "Seminar Hall A", 60,
     "Understand transformers, tokenisation and prompt design, then build a small retrieval-augmented assistant."),
    ("Ethical Hacking Fundamentals", "Neha Kulkarni", "Security Engineer, CyberSafe Labs", "cybersecurity", 8, (9, 30), (12, 30), "Lab 1, CS Block", 24,
     "Reconnaissance, web vulnerabilities and responsible disclosure in a sandboxed practice environment."),
    ("Docker & Kubernetes for Researchers", "Arjun Nair", "Platform Lead, CloudNine", "cloud-devops", 10, (10, 0), (16, 0), "Lab 2, CS Block", 20,
     "Package reproducible experiments in containers and deploy them to a small Kubernetes cluster."),
    ("Colloquium: Graph Neural Networks in Drug Discovery", "Dr. Meera Iyer", "Visiting Researcher, IISc", "research-colloquium", 12, (15, 0), (16, 30), "Auditorium", 120,
     "A research talk on message-passing networks and their use in molecular property prediction."),
    ("Data Pipelines with Apache Airflow", "Rohan Das", "Senior Data Engineer, Streamline", "data-engineering", 15, (10, 0), (14, 0), "Lab 4, CS Block", 28,
     "Design, schedule and monitor reliable batch pipelines with Airflow, including backfills and alerting."),
    ("Practical Cryptography for Developers", "Dr. Sameer Joshi", "Professor, Information Security", "cybersecurity", 18, (11, 0), (13, 30), "Seminar Hall B", 45,
     "Hashing, symmetric and public-key encryption and the common mistakes that break real systems."),
    ("Frontend Performance Engineering", "Kavya Reddy", "Staff Engineer, Pixelwave", "web-software", 21, (14, 0), (17, 0), "Lab 3, CS Block", 30,
     "Measure and improve Core Web Vitals with profiling, code splitting and smart caching."),
    ("Reinforcement Learning from Scratch", "Prof. Vikram Menon", "Head, Applied AI Lab", "ai-machine-learning", 24, (9, 30), (13, 30), "Lab 5, AI Wing", 25,
     "Implement Q-learning and policy gradients in Python and train agents in a classic control environment."),
    ("Colloquium: Quantum Algorithms for Optimisation", "Dr. Farhan Ali", "Research Scientist, QuantumWorks", "research-colloquium", 27, (16, 0), (17, 30), "Auditorium", 120,
     "An overview of QAOA, variational methods and the current limits of near-term quantum hardware."),
    ("SQL Performance Tuning Clinic", "Rohan Das", "Senior Data Engineer, Streamline", "data-engineering", 30, (10, 0), (12, 30), "Lab 4, CS Block", 26,
     "Bring a slow query and learn to read execution plans, design indexes and rewrite for speed."),
    ("Git & GitHub for Collaborative Projects", "Dr. Ananya Rao", "Associate Professor, Software Engineering", "web-software", 33, (10, 0), (12, 0), "Lab 2, CS Block", 40,
     "Branching strategies, pull requests, code review and release tagging for team projects."),
    ("Serverless Architectures on the Cloud", "Arjun Nair", "Platform Lead, CloudNine", "cloud-devops", -6, (10, 0), (13, 0), "Lab 2, CS Block", 30,
     "Event-driven design with functions, queues and managed databases."),
    ("Colloquium: Trustworthy AI Systems", "Dr. Meera Iyer", "Visiting Researcher, IISc", "research-colloquium", -13, (15, 0), (16, 30), "Auditorium", 120,
     "Fairness, robustness and interpretability in deployed machine-learning systems."),
    ("Intro to Computer Vision with PyTorch", "Prof. Vikram Menon", "Head, Applied AI Lab", "ai-machine-learning", -20, (10, 0), (15, 0), "Lab 5, AI Wing", 25,
     "Train and evaluate convolutional networks for image classification."),
    ("Secure Coding Workshop", "Neha Kulkarni", "Security Engineer, CyberSafe Labs", "cybersecurity", -28, (14, 0), (17, 0), "Lab 1, CS Block", 24,
     "OWASP Top 10 with code reviews, fixes and automated scanning."),
]

DEMO_USERS = [
    ("coordinator", "Dr. Priya Sharma", "coordinator@example.com", "Coord@12345", True),
    ("student", "Aarav Patel", "student@example.com", "Student@12345", False),
    ("meera", "Meera Joshi", "meera@example.com", "Student@12345", False),
    ("kabir", "Kabir Singh", "kabir@example.com", "Student@12345", False),
    ("sana", "Sana Khan", "sana@example.com", "Student@12345", False),
]


class Command(BaseCommand):
    help = "Create demonstration users, workshops, registrations and proposals."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing demo workshops/proposals first.")

    def handle(self, *args, **options):
        if options["reset"]:
            Workshop.objects.filter(title__in=[row[0] for row in WORKSHOPS]).delete()
            Proposal.objects.filter(submitter_email__endswith="@example.com").delete()

        group, _ = Group.objects.get_or_create(name="Coordinators")
        users = {}
        for username, full_name, email, password, coordinator in DEMO_USERS:
            user, created = User.objects.get_or_create(username=username, defaults={"email": email})
            if created:
                user.first_name, _, user.last_name = full_name.partition(" ")
                user.set_password(password)
                user.save()
            if coordinator:
                user.groups.add(group)
            users[username] = user

        today = timezone.localdate()
        workshops = []
        for title, speaker, role, slug, offset, start, end, venue, seats, description in WORKSHOPS:
            workshop, _ = Workshop.objects.update_or_create(
                title=title,
                defaults=dict(
                    speaker_name=speaker, speaker_title=role, category=Category.objects.filter(slug=slug).first(),
                    date=today + timedelta(days=offset), start_time=time(*start), end_time=time(*end),
                    venue=venue, seat_limit=seats, description=description, registration_open=True,
                    created_by=users["coordinator"],
                ),
            )
            workshops.append(workshop)

        # Registrations: spread demo students across workshops; fill one upcoming workshop completely.
        students = [users[name] for name in ("student", "meera", "kabir", "sana")]
        for index, workshop in enumerate(workshops):
            for student in students[: (index % 4) + 1]:
                Registration.objects.get_or_create(workshop=workshop, user=student)
        full_candidate = workshops[2]
        full_candidate.seat_limit = max(len(students), 4)
        full_candidate.save()
        for student in students:
            Registration.objects.get_or_create(workshop=full_candidate, user=student)

        if not Proposal.objects.filter(submitter_email__endswith="@example.com").exists():
            samples = [
                ("Mobile App Development with Flutter", "Ishita Verma", 40, 25, "Lab 2, CS Block", "pending",
                 "A beginner-friendly workshop to build and publish a cross-platform mobile app with Flutter."),
                ("MLOps: Taking Models to Production", "Dr. Sandeep Rao", 45, 35, "Seminar Hall A", "approved",
                 "Experiment tracking, model registries, CI/CD and monitoring for machine learning systems."),
                ("Blockchain Basics", "Tarun Mehta", 35, 50, "Seminar Hall B", "rejected",
                 "An introduction to distributed ledgers and smart contracts for first-year students."),
            ]
            for title, speaker, days, capacity, venue, status, description in samples:
                Proposal.objects.create(
                    title=title, speaker_name=speaker, suggested_date=today + timedelta(days=days), venue=venue,
                    expected_capacity=capacity, description=description, submitter_name="Aarav Patel",
                    submitter_email="student@example.com", submitter=users["student"], status=status,
                    reviewer_notes="Outside the current semester plan." if status == "rejected" else "",
                )

        self.stdout.write(self.style.SUCCESS(f"Demo data ready: {Workshop.objects.count()} workshops."))
        self.stdout.write("Coordinator login:  coordinator / Coord@12345")
        self.stdout.write("Student login:      student / Student@12345")
