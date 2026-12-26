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
from .models import College, Cutoff, History, Saved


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

    def test_combined_sc(self):
        from .models import Category

        row = Cutoff.objects.filter(
            category__name="SC",
            exam__name="TG EAPCET",
            gender="Female",
            locality="Local",
        ).first()
        for name, value in [("SC-I", 5000), ("SC-II", None), ("SC-III", 25000)]:
            row.pk = None
            row.category = Category.objects.create(name=name)
            row.closing_rank = value
            row.save()
        categories = self.client.get("/api/options/").json()["category"]
        self.assertEqual([c for c in categories if c.startswith("SC")], ["SC"])
        result = self.predict(category="SC", include_ambitious=True).json()
        self.assertEqual(result["count"], 6)
        self.assertEqual(result["results"][0]["closing_rank"], 5000)
        self.assertEqual(result["results"][0]["closing_rank_max"], 25000)
        self.assertEqual(result["results"][0]["chance"], "Ambitious")
        self.assertEqual(self.predict(category="SC").json()["count"], 5)
        self.assertEqual(self.client.get("/api/cutoffs/").json()["count"], 192)

    def test_closest_cutoffs_first(self):
        records = Cutoff.objects.filter(
            exam__name="TG EAPCET",
            category__name="OC",
            gender="Female",
            locality="Local",
        ).order_by("pk")
        for row, rank in zip(
            records, [151659, 44999, 45001, 45000, None, 47000], strict=True
        ):
            row.closing_rank = rank
            row.save()
        result = self.predict(rank=45000).json()
        self.assertEqual(
            [r["closing_rank"] for r in result["results"]],
            [45000, 45001, 47000, 151659],
        )
        self.assertEqual(self.predict(rank=151660).json()["count"], 0)

    def test_invalid(self):
        for rank in [0, -2, 1.5, "abc", None]:
            self.assertEqual(self.predict(rank=rank).status_code, 400)
        self.assertEqual(self.predict(category="missing").status_code, 400)

    def test_rank_sort(self):
        Cutoff.objects.filter(pk=Cutoff.objects.first().pk).update(closing_rank=None)
        url = "/api/cutoffs/"
        for direction in ("asc", "desc"):
            rows = []
            for page in range(1, 4):
                rows.extend(
                    self.client.get(
                        url,
                        {
                            "college": self.college.pk,
                            "rank_order": direction,
                            "page": page,
                        },
                    ).json()["results"]
                )
            ranks = [r["closing_rank"] for r in rows]
            self.assertEqual(
                ranks, sorted(ranks[:-1], reverse=direction == "desc") + [None]
            )
            self.assertEqual(len({r["id"] for r in rows}), 32)
            response = self.client.post(
                "/api/predict/?rank_order=" + direction, self.params, format="json"
            )
            values = [r["closing_rank"] for r in response.json()["results"]]
            self.assertEqual(values, sorted(values, reverse=direction == "desc"))
        self.assertEqual(History.objects.count(), 0)
        self.assertEqual(self.client.get(url, {"rank_order": "bad"}).status_code, 400)

    def test_historical_filters(self):
        url = "/api/cutoffs/"
        filters = {
            "college": self.college.pk,
            "branch": "Electronics and Communication Engineering",
        }
        self.assertEqual(self.client.get(url, filters).json()["count"], 16)
        for gender in ("Male", "Female"):
            rows = self.client.get(url, filters | {"gender": gender}).json()
            self.assertEqual(rows["count"], 8)
            self.assertTrue(
                all(
                    row["gender"] == gender
                    and row["branch"] == filters["branch"]
                    and row["college_id"] == self.college.pk
                    for row in rows["results"]
                )
            )
        self.assertEqual(self.client.get(url, {"gender": "unknown"}).status_code, 400)
        self.assertEqual(self.client.get(url, {"branch": "absent"}).json()["count"], 0)

    def test_filters(self):
        result = self.predict(
            category="ST",
            branch="Computer Science and Engineering",
            include_ambitious=True,
        ).json()
        self.assertEqual(result["count"], 3)
        self.assertEqual({r["category"] for r in result["results"]}, {"ST"})
        self.assertEqual(
            {r["chance"] for r in result["results"]}, {"Safe", "Moderate", "Ambitious"}
        )
        self.assertEqual(self.predict(max_fee=60000).json()["count"], 1)
        self.assertEqual(self.predict(district="Hyderabad").json()["count"], 1)
        self.assertEqual(
            self.predict(exam="AP EAPCET", locality="Non-local").json()["count"], 5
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


class CollegeImportTests(TestCase):
    url = "/admin/core/college/upload/"

    def setUp(self):
        self.admin = User.objects.create(
            username="manager", is_staff=True, is_superuser=True
        )
        self.client.force_login(self.admin)

    def test_csv_preview_confirm(self):
        self.assertContains(
            self.client.get("/admin/core/college/"), "Import CSV / Excel"
        )
        csv = (
            b"code,name,city,district,affiliation,demo\nA,Alpha,X,Y,Z,0\nB,Beta,X,Y,Z,1"
        )
        response = self.client.post(
            self.url, {"file": SimpleUploadedFile("catalog.csv", csv)}
        )
        self.assertContains(response, "Confirm import (2)")
        self.assertEqual(College.objects.count(), 0)
        self.client.post(self.url, {"confirm": response.context["token"]})
        self.assertEqual(College.objects.count(), 2)
        self.assertFalse(College.objects.get(code="A").demo)
        self.assertContains(
            self.client.post(self.url, {"file": SimpleUploadedFile("again.csv", csv)}),
            "Duplicate college code",
        )
        self.assertEqual(College.objects.count(), 2)

    def test_excel_template(self):
        from openpyxl import load_workbook

        book = load_workbook(
            io.BytesIO(self.client.get(self.url + "?template=xlsx").content)
        )
        book.active.append(["AAA", "Alpha", "Town", "District", "University", 0])
        output = io.BytesIO()
        book.save(output)
        response = self.client.post(
            self.url, {"file": SimpleUploadedFile("colleges.xlsx", output.getvalue())}
        )
        self.assertContains(response, "Confirm import (1)")
        self.client.post(self.url, {"confirm": response.context["token"]})
        self.assertTrue(College.objects.filter(code="AAA").exists())

    def test_invalid_rows_and_permissions(self):
        csv = b"code,name,city,district,affiliation,demo\nA,Alpha,X,Y,Z,0\na,Beta,X,Y,Z,1\nB,,X,Y,Z,0"
        response = self.client.post(
            self.url, {"file": SimpleUploadedFile("invalid.csv", csv)}
        )
        self.assertContains(response, "Row 3")
        self.assertContains(response, "Row 4")
        self.assertNotContains(response, "Confirm import")
        self.assertFalse(College.objects.exists())
        self.admin.is_superuser = False
        self.admin.save()
        self.assertEqual(self.client.get(self.url).status_code, 403)


class FinalPhaseTests(TestCase):
    def test_tg_matrix(self):
        import csv

        from django.conf import settings
        from django.core.files import File

        from .models import Branch, Exam

        folder = settings.BASE_DIR.parent
        path = folder / "TG-EAPCET-2025-Final-Phase-Cutoffs.csv"
        if not path.exists() or not (folder / "TG-EAPCET-2025-Colleges.csv").exists():
            self.skipTest("Local TG statement files unavailable")
        Exam.objects.create(name="TG EAPCET")
        Branch.objects.create(code="IT", name="Information Technology")
        with open(
            folder / "TG-EAPCET-2025-Colleges.csv", encoding="utf-8-sig"
        ) as source:
            College.objects.bulk_create(
                [College(**row) for row in csv.DictReader(source)]
            )
        for _ in range(2):
            with path.open("rb") as handle:
                self.assertEqual(ingest(File(handle)), 20922)
        self.assertEqual(Cutoff.objects.count(), 20922)
        self.assertEqual(Cutoff.objects.filter(closing_rank=None).count(), 968)
        data = {
            "exam": "TG EAPCET",
            "year": 2026,
            "round": "Final Phase",
            "category": "SC",
            "gender": "Female",
            "rank": 12000,
            "locality": "Unspecified",
            "branch": "COMPUTER SCIENCE AND ENGINEERING",
            "district": "HYD",
        }
        results = APIClient().post("/api/predict/", data, format="json").json()
        self.assertTrue(results["count"])
        self.assertTrue(
            all(
                r["category"] == "SC" and r["gender"] == "Female"
                for r in results["results"]
            )
        )
        self.assertEqual(
            Cutoff.objects.get(
                offering__college__code="AARM",
                offering__branch__code="CSE",
                category__name="SC-II",
                gender="Female",
            ).closing_rank,
            97072,
        )
        data["locality"] = "Local"
        self.assertEqual(
            APIClient().post("/api/predict/", data, format="json").json()["count"], 0
        )
