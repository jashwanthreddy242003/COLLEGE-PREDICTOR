import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from openpyxl import Workbook

from .evidence import HEADER, insert_facts, read_facts
from .models import College, CollegeFact


class EvidenceTests(TestCase):
    def setUp(self):
        self.colleges = [
            College.objects.create(
                code=f"C{i}",
                name=f"College {i}",
                district="RR",
                city="Town",
                affiliation="OU",
            )
            for i in range(5)
        ]
        self.row = [
            "C0",
            "Gym",
            "",
            "",
            "Available",
            "verified",
            "https://example.org/gym",
            "2025-01-01",
        ]

    def csv(self):
        return SimpleUploadedFile(
            "facts.csv", (",".join(HEADER) + "\n" + ",".join(self.row)).encode()
        )

    def test_import_and_review(self):
        self.assertEqual(insert_facts(read_facts(self.csv())), 1)
        self.assertEqual(insert_facts(read_facts(self.csv())), 0)
        self.row[4:7] = ["", "absent", "https://example.org/facilities"]
        book = Workbook()
        book.active.append(HEADER)
        book.active.append(self.row)
        stream = io.BytesIO()
        book.save(stream)
        insert_facts(read_facts(SimpleUploadedFile("facts.xlsx", stream.getvalue())))
        self.assertEqual(CollegeFact.objects.filter(status="review").count(), 1)
        result = self.client.get(f"/api/colleges/{self.colleges[0].pk}/").json()
        self.assertEqual(len(result["sections"]), 10)
        self.assertEqual(len(result["facts"]), 1)

    def test_invalid_website(self):
        self.row[1] = "Website"
        self.row[4] = "javascript:alert()"
        with self.assertRaises(ValueError):
            read_facts(self.csv())

    def test_comparison_limit(self):
        ids = [c.pk for c in self.colleges]
        for n, expected in [(4, 200), (5, 400)]:
            self.assertEqual(
                self.client.get("/api/compare/", {"id": ids[:n]}).status_code, expected
            )
