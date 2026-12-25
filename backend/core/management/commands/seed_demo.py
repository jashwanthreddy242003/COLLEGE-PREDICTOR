import csv

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.imports import ingest
from core.models import Branch, Category, College, Exam, Offering, Round


class Command(BaseCommand):
    help = "Load fictional sample data into an empty or demo catalog"

    @transaction.atomic
    def handle(self, *args, **kwargs):
        if College.objects.filter(demo=False).exists():
            raise CommandError("Use a separate demo database")
        folder = settings.BASE_DIR.parent / "database"
        for model, names in [
            (Exam, ["TG EAPCET", "AP EAPCET"]),
            (Category, ["OC", "BC-A", "SC", "ST"]),
            (Round, ["Round 1"]),
        ]:
            for name in names:
                model.objects.get_or_create(name=name)
        with open(folder / "demo-colleges.csv") as file:
            for row in csv.DictReader(file):
                college, _ = College.objects.get_or_create(
                    code=row["code"], defaults=row
                )
                for code, name in [
                    ("CSE", "Computer Science and Engineering"),
                    ("ECE", "Electronics and Communication Engineering"),
                ]:
                    branch, _ = Branch.objects.get_or_create(
                        code=code, defaults={"name": name}
                    )
                    Offering.objects.get_or_create(college=college, branch=branch)
        with open(folder / "demo-cutoffs.csv", "rb") as file:
            self.stdout.write(f"Loaded {ingest(file)} demonstration cutoffs")
