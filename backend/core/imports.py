import csv
import io
import zipfile

from django.core.exceptions import ValidationError
from django.db import transaction
from openpyxl import load_workbook

from .models import Category, Cutoff, Exam, Fee, Offering, Round

FIELDS = [
    "exam",
    "year",
    "round",
    "category",
    "gender",
    "locality",
    "college",
    "branch",
    "closing_rank",
    "fee",
    "source",
]


def read_rows(file):
    if file.name.lower().endswith(".csv"):
        yield from csv.reader(io.StringIO(file.read().decode("utf-8-sig")), strict=True)
    elif file.name.lower().endswith(".xlsx"):
        with zipfile.ZipFile(file) as archive:
            if sum(x.file_size for x in archive.infolist()) > 50_000_000:
                raise ValueError("Workbook too large")
        book = load_workbook(file, read_only=True, keep_links=False)
        try:
            if book.active.max_column != len(FIELDS):
                raise ValueError("Check column count")
            yield from book.active.values
        finally:
            book.close()
    else:
        raise ValueError("Expected CSV or XLSX")


@transaction.atomic
def ingest(file):
    if getattr(file, "size", 0) > 5_000_000:
        raise ValueError("Maximum size is 5 MB")
    rows = read_rows(file)
    if list(next(rows, ())) != FIELDS:
        raise ValueError("Expected " + ", ".join(FIELDS))
    exams, categories, rounds = (
        {x.name: x for x in model.objects.all()} for model in (Exam, Category, Round)
    )
    offerings = {
        (x.college.code, x.branch.code): x
        for x in Offering.objects.select_related("college", "branch")
    }
    seen = set()
    fees = {}
    for n, row in enumerate(rows, 2):
        if n > 20001:
            raise ValueError("Split files into 20,000 rows or fewer")
        try:
            e, y, r, c, g, l, code, b, rank, amount, src = [
                "" if v is None else str(v).strip() for v in row
            ]
            offering = offerings[code, b]
            year = int(y)
            key = (e, year, r, c, g, l, code, b)
            if key in seen:
                raise ValueError("Duplicate cutoff")
            seen.add(key)
            if src.startswith(("=", "+", "-", "@")):
                raise ValueError("Invalid source")
            attrs = {
                "offering": offering,
                "exam": exams[e],
                "year": year,
                "round": rounds[r],
                "category": categories[c],
                "gender": g,
                "locality": l,
            }
            values = {"closing_rank": int(rank) if rank else None, "source": src}
            Cutoff(**attrs, **values).clean_fields()
            Cutoff.objects.update_or_create(**attrs, defaults=values)
            if amount:
                fee = int(amount)
                if fees.setdefault((offering.pk, year), fee) != fee:
                    raise ValueError("Conflicting annual fee")
                Fee(offering=offering, year=year, amount=fee, source=src).clean_fields()
                Fee.objects.update_or_create(
                    offering=offering,
                    year=year,
                    defaults={"amount": fee, "source": src},
                )
        except (ValueError, KeyError, ValidationError) as exc:
            raise ValueError(f"Row {n} — check codes and values. {exc}") from exc
    if not seen:
        raise ValueError("No cutoff rows")
    return len(seen)
