import csv
import io
import zipfile

from django.core.exceptions import ValidationError
from django.db import transaction
from openpyxl import load_workbook

from .models import Branch, Category, College, Cutoff, Exam, Fee, Offering, Round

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


def read_rows(file, fields=FIELDS):
    if file.name.lower().endswith(".csv"):
        yield from csv.reader(io.StringIO(file.read().decode("utf-8-sig")), strict=True)
    elif file.name.lower().endswith(".xlsx"):
        with zipfile.ZipFile(file) as archive:
            if sum(x.file_size for x in archive.infolist()) > 50_000_000:
                raise ValueError("Workbook too large")
        book = load_workbook(file, read_only=True, keep_links=False)
        try:
            if book.active.max_column != len(fields) and not (
                fields is FIELDS and book.active.max_column == len(TG_FIELDS)
            ):
                raise ValueError("Check column count")
            yield from book.active.values
        finally:
            book.close()
    else:
        raise ValueError("Expected CSV or XLSX")


COLLEGE_FIELDS = ["code", "name", "city", "district", "affiliation", "demo"]


def college_preview(file):

    if file.size > 5_000_000:
        raise ValueError("Maximum file size is 5 MB.")
    rows = read_rows(file, COLLEGE_FIELDS)
    if [str(v).strip().lower() for v in next(rows, ())] != COLLEGE_FIELDS:
        raise ValueError(
            "Use the template headers in order: " + ", ".join(COLLEGE_FIELDS)
        )
    existing = {c.casefold() for c in College.objects.values_list("code", flat=True)}
    seen, records, errors = set(), [], []
    for number, row in enumerate(rows, 2):
        if number > 2001:
            raise ValueError("Upload up to 2,000 rows per file.")
        values = ["" if v is None else str(v).strip() for v in row]
        if not any(values):
            continue
        try:
            if len(values) != len(COLLEGE_FIELDS):
                raise ValueError("Expected six columns.")
            if any(v.startswith("=") for v in values):
                raise ValueError("Use plain values instead of formulas.")
            data = dict(zip(COLLEGE_FIELDS, values, strict=True))
            if data["demo"] not in ("0", "1"):
                raise ValueError("Set demo to 0 for real colleges or 1 for examples.")
            data["demo"] = data["demo"] == "1"
            College(**data).clean_fields()
            key = data["code"].casefold()
            if key in existing or key in seen:
                raise ValueError(f"Duplicate college code {data['code']}.")
            seen.add(key)
            records.append(data)
        except (ValidationError, ValueError) as exc:
            errors.append(f"Row {number} — {str(exc)[:250]}")
            if len(errors) == 20:
                break
    if not records and not errors:
        raise ValueError("Add at least one college below the header.")
    return records, errors


@transaction.atomic
def ingest(file):
    if getattr(file, "size", 0) > 5_000_000:
        raise ValueError("Maximum size is 5 MB")
    rows = read_rows(file)
    header = list(next(rows, ()))
    if header == TG_FIELDS:
        return ingest_tg_final(rows)
    if header != FIELDS:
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


TG_CATEGORIES = [
    "OC",
    "BC-A",
    "BC-B",
    "BC-C",
    "BC-D",
    "BC-E",
    "SC-I",
    "SC-II",
    "SC-III",
    "ST",
    "EWS",
]
TG_FIELDS = [
    "exam",
    "year",
    "round",
    "college",
    "branch",
    "branch_name",
    "pdf_page",
] + [f"{category}_{group}" for category in TG_CATEGORIES for group in ("BOYS", "GIRLS")]


def ingest_tg_final(rows):
    """Read the 2025 final-phase matrix inside ingest's transaction."""
    exam = Exam.objects.get(name="TG EAPCET")
    phase, _ = Round.objects.get_or_create(name="Final Phase")
    categories = [Category.objects.get_or_create(name=c)[0] for c in TG_CATEGORIES]
    colleges = {c.code: c for c in College.objects.filter(demo=False)}
    branches = list(Branch.objects.all())
    by_code = {b.code: b for b in branches}
    by_name = {b.name.casefold(): b for b in branches}
    # Equivalent legacy catalogue codes. Preserve existing branch IDs and names.
    aliases = {"INF": "IT", "MEC": "ME", "ANE": "AER", "AIM": "AIML", "AID": "AIDS"}
    known = {(o.college_id, o.branch_id): o for o in Offering.objects.all()}
    batch, seen, names = [], set(), {}
    for n, row in enumerate(rows, 2):
        if n > 952 or len(row) != len(TG_FIELDS):
            raise ValueError(f"Row {n}: expected the 951-row TG final-phase matrix.")
        exam_name, year, phase_name, code, b, name, page, *ranks = [
            str(x).strip() for x in row
        ]
        if (
            (exam_name, year, phase_name) != ("TG EAPCET", "2025", "Final Phase")
            or not page.isdecimal()
            or not 1 <= int(page) <= 33
        ):
            raise ValueError(f"Row {n}: invalid exam, year, round or PDF page.")
        if code not in colleges:
            raise ValueError(f"Row {n}: import the real college {code} first.")
        if (
            not b.isalnum()
            or len(b) > 20
            or not name
            or len(name) > 100
            or names.setdefault(b, name) != name
        ):
            raise ValueError(f"Row {n}: invalid or inconsistent branch.")
        branch = (
            by_code.get(b)
            or by_name.get(name.casefold())
            or by_code.get(aliases.get(b))
        )
        if not branch:
            branch = Branch.objects.create(code=b, name=name)
            by_name[name.casefold()] = branch
        by_code[b] = branch
        key = (colleges[code].pk, branch.pk)
        if key in seen:
            raise ValueError(f"Row {n}: duplicate college and branch.")
        seen.add(key)
        if key not in known:
            known[key] = Offering.objects.create(college=colleges[code], branch=branch)
        for i, rank in enumerate(ranks):
            if rank != "NA" and (
                not rank.isdecimal() or not 1 <= int(rank) <= 2147483647
            ):
                raise ValueError(f"Row {n}: invalid rank in {TG_FIELDS[7 + i]}.")
            batch.append(
                Cutoff(
                    exam=exam,
                    year=2025,
                    round=phase,
                    offering=known[key],
                    category=categories[i // 2],
                    gender=("Male", "Female")[i % 2],
                    locality="Unspecified",
                    closing_rank=None if rank == "NA" else int(rank),
                    source=f"TGEAPCET_2025_FINALPHASE_LASTRANKS.pdf · p. {page} · {code}/{b}",
                )
            )
    if len(seen) != 951 or len(names) != 46 or len({k[0] for k in seen}) != 163:
        raise ValueError("Expected 163 colleges, 46 branch codes and 951 offerings.")
    Cutoff.objects.bulk_create(
        batch,
        batch_size=500,
        update_conflicts=True,
        update_fields=["closing_rank", "source"],
    )
    return len(batch)
