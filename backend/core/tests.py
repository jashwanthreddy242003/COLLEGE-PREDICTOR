import io

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from openpyxl import Workbook
from rest_framework.test import APIClient

from .api import chance
from .imports import FIELDS, ingest
from .models import College, Cutoff, Saved


class ApplicationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")
        cls.college = College.objects.first()
        cls.params = {
            "exam": "TG EAPCET",
            "rank": 12000,
            "year": 2026,
            "category": "OC",
            "gender": "Female",
            "locality": "Local",
            "round": "Round 1",
        }
        cls.user = User.objects.create_user(username="alex")

    def setUp(self):
        self.client = APIClient()

    def predict(self, **kwargs):
        return self.client.post("/api/predict/", self.params | kwargs, format="json")

    def test_auth(self):
        credentials = {"username": "student", "password": "Example-TestPass-832!"}
        self.assertEqual(
            self.client.post("/api/register/", credentials).status_code, 201
        )
        self.assertFalse(
            User.objects.get(username="student").password == credentials["password"]
        )
        tokens = self.client.post("/api/login/", credentials).json()
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + tokens["access"])
        self.assertEqual(
            self.client.patch("/api/me/", {"district": "Hyderabad"}).status_code, 200
        )
        self.assertEqual(
            self.client.post(
                "/api/logout/", {"refresh": tokens["refresh"]}
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/api/refresh/", {"refresh": tokens["refresh"]}
            ).status_code,
            401,
        )

    def test_chance(self):
        self.assertEqual(
            [chance(r, 100) for r in [80, 81, 100, 101]],
            ["Safe", "Moderate", "Moderate", "Ambitious"],
        )

    def test_invalid(self):
        for rank in [0, -2, 1.5, "abc", None]:
            self.assertEqual(self.predict(rank=rank).status_code, 400)
        self.assertEqual(self.predict(category="missing").status_code, 400)

    def test_filters(self):
        result = self.predict(
            category="ST", branch="Computer Science and Engineering"
        ).json()
        self.assertEqual(result["count"], 3)
        self.assertEqual({r["category"] for r in result["results"]}, {"ST"})
        self.assertEqual(
            {r["chance"] for r in result["results"]}, {"Safe", "Moderate", "Ambitious"}
        )
        self.assertEqual(self.predict(max_fee=60000).json()["count"], 2)
        self.assertEqual(self.predict(district="Hyderabad").json()["count"], 2)
        self.assertEqual(
            self.predict(exam="AP EAPCET", locality="Non-local").json()["count"], 6
        )

    def test_missing(self):
        self.assertEqual(self.predict(year=2024).json()["count"], 0)
        Cutoff.objects.update(closing_rank=None)
        self.assertEqual(self.predict().json()["missing"], 6)

    def test_private(self):
        for path in ["me", "history", "saved"]:
            self.assertEqual(self.client.get("/api/" + path + "/").status_code, 401)
        self.client.force_authenticate(self.user)
        url = f"/api/saved/{self.college.pk}/"
        self.assertEqual(self.client.put(url).status_code, 204)
        self.predict()
        self.assertEqual(self.client.get("/api/history/").json()["count"], 1)
        self.client.force_authenticate(User.objects.create_user(username="other"))
        self.assertEqual(self.client.get("/api/history/").json()["count"], 0)
        self.client.delete(url)
        self.assertEqual(Saved.objects.count(), 1)

    def test_relation(self):
        Saved.objects.create(user=self.user, college=self.college)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Saved.objects.create(user=self.user, college=self.college)
        self.college.delete()
        self.assertFalse(Saved.objects.exists())

    def test_public(self):
        self.assertIn("TG EAPCET", self.client.get("/api/options/").json()["exam"])
        self.assertEqual(
            self.client.get("/api/colleges/?search=cedar").json()["count"], 1
        )
        self.assertEqual(
            self.client.get(f"/api/colleges/{self.college.pk}/").status_code, 200
        )
        self.assertEqual(self.client.get("/api/cutoffs/").json()["count"], 192)
        ids = list(College.objects.values_list("pk", flat=True)[:2])
        self.assertEqual(len(self.client.get("/api/compare/", {"id": ids}).json()), 2)
        self.assertEqual(self.client.get("/api/compare/").status_code, 400)
        self.assertEqual(
            self.client.post(
                "/api/contact/", {"email": "a@example.org", "message": "Hello"}
            ).status_code,
            201,
        )

    def test_admin(self):
        url = "/admin/core/cutoff/upload/"
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(url).status_code, 302)
        self.user.is_staff = True
        self.user.save()
        self.assertEqual(self.client.get(url).status_code, 403)
        self.user.is_superuser = True
        self.user.save()
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_csv_rollback(self):
        csv = (
            ",".join(FIELDS)
            + "\nTG EAPCET,2025,Round 1,OC,Female,Local,DEMO1,CSE,1,60000,Demo\nbad"
        )
        with self.assertRaises(ValueError):
            ingest(SimpleUploadedFile("bad.csv", csv.encode()))
        self.assertFalse(Cutoff.objects.filter(closing_rank=1).exists())

    def test_excel(self):
        book = Workbook()
        book.active.append(FIELDS)
        book.active.append(
            [
                "TG EAPCET",
                2025,
                "Round 1",
                "OC",
                "Female",
                "Local",
                "DEMO1",
                "CSE",
                11000,
                60000,
                "Demo",
            ]
        )
        output = io.BytesIO()
        book.save(output)
        self.assertEqual(ingest(SimpleUploadedFile("test.xlsx", output.getvalue())), 1)
        self.assertTrue(Cutoff.objects.filter(closing_rank=11000).exists())
