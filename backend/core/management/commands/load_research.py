import csv
from collections import defaultdict
from datetime import date
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from core.catalog import FIELDS
from core.evidence import insert_facts, published, read_facts
from core.imports import TG_CATEGORIES
from core.models import Branch, Category, College, Cutoff, Exam, Fee, Offering, Round

ROOT = Path(__file__).resolve().parents[4] / "database"


class Command(BaseCommand):
    help = "Merge sourced data in resumable batches without replacing user edits."

    def add_arguments(self, parser):
        parser.add_argument("--report", type=Path, help="Write a coverage CSV here")

    @transaction.atomic
    def bootstrap(self):
        if College.objects.exists():
            return
        Exam.objects.get_or_create(name="TG EAPCET")
        for name in TG_CATEGORIES:
            Category.objects.get_or_create(name=name)
        with (ROOT / "catalog.csv").open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                key = row.pop("branch")
                name = row.pop("title")
                college, _ = College.objects.get_or_create(
                    code=row.pop("code"), defaults=row
                )
                branch, _ = Branch.objects.get_or_create(
                    code=key, defaults={"name": name}
                )
                Offering.objects.get_or_create(college=college, branch=branch)

    def handle(self, **options):
        self.bootstrap()
        facts = defaultdict(list)
        with (ROOT / "college-facts.csv").open("rb") as file:
            for r in read_facts(file):
                facts[r.college.code].append(r)
        with (ROOT / "rounds-2025.csv").open(encoding="utf8") as file:
            rows = [[*r[:5], "2025", "", *r[5:]] for r in list(csv.reader(file))[1:]]
        with (ROOT / "earlier-rounds.csv").open(encoding="utf8") as file:
            rows.extend(list(csv.reader(file))[1:])
        exam = Exam.objects.get(name="TG EAPCET")
        categories = [Category.objects.get(name=c) for c in TG_CATEGORIES]
        legacy_categories = categories[:6] + [
            Category.objects.get_or_create(name="SC")[0],
            Category.objects.get(name="ST"),
        ]
        phases = {
            name: Round.objects.get_or_create(name=name)[0]
            for name in {r[2] for r in rows}
        }
        codes = sorted(facts)
        report = []
        for start in range(0, len(codes), 15):
            batch = codes[start : start + 15]
            with transaction.atomic():
                insert_facts([r for c in batch for r in facts[c]])
                offers = {
                    (o.college.code, o.branch.code): o
                    for o in Offering.objects.select_related(
                        "college", "branch"
                    ).filter(college__code__in=batch)
                }
                known = {
                    (r.offering_id, r.year, r.round_id, r.category_id, r.gender): r
                    for r in Cutoff.objects.filter(
                        exam=exam,
                        year__in=[2023, 2024, 2025],
                        locality="Unspecified",
                        offering__college__code__in=batch,
                    )
                }
                problems = defaultdict(set)
                new, updates = [], []
                historical_rates = []
                for (
                    code,
                    branch,
                    phase,
                    source,
                    checked,
                    start_year,
                    amount,
                    *values,
                ) in rows:
                    if code not in batch:
                        continue
                    o = offers[code, branch]
                    year = int(start_year)
                    if amount:
                        historical_rates.append(
                            (o, year, int(amount), source, date.fromisoformat(checked))
                        )
                    labels = categories if year == 2025 else legacy_categories
                    if len(values) != 2 * len(labels):
                        raise ValueError("Check rank columns")
                    for i, value in enumerate(values):
                        gender = ("Male", "Female")[i % 2]
                        cat = labels[i // 2]
                        rank = None if value == "NA" else int(value)
                        old = known.get((o.pk, year, phases[phase].pk, cat.pk, gender))
                        if not old:
                            new.append(
                                Cutoff(
                                    offering=o,
                                    year=year,
                                    category=cat,
                                    round=phases[phase],
                                    exam=exam,
                                    gender=gender,
                                    locality="Unspecified",
                                    closing_rank=rank,
                                    source=source,
                                    verified_on=date.fromisoformat(checked),
                                )
                            )
                        elif old.closing_rank != rank:
                            problems[code].add(
                                f"Conflicting {year} {phase} {branch} {cat.name} {gender}"
                            )
                        elif old.source.startswith(
                            "TGEAPCET_2025_FINALPHASE_LASTRANKS.pdf"
                        ):
                            old.source = source
                            old.verified_on = date.fromisoformat(checked)
                            updates.append(old)
                Cutoff.objects.bulk_create(new, batch_size=500)
                Cutoff.objects.bulk_update(
                    updates, ["source", "verified_on"], batch_size=300
                )
                rates = {
                    (r.offering_id, r.year): r
                    for r in Fee.objects.filter(offering__college__code__in=batch)
                }
                fees = []
                for offer, yr, tuition, link, verified in historical_rates:
                    old = rates.get((offer.id, yr))
                    if not old:
                        fees.append(
                            Fee(
                                offering=offer,
                                year=yr,
                                amount=tuition,
                                source=link,
                                verified_on=verified,
                            )
                        )
                    elif old.amount != tuition:
                        problems[offer.college.code].add(
                            f"Tuition conflict {yr} {offer.branch.code}"
                        )
                for college in (
                    College.objects.filter(code__in=batch)
                    .prefetch_related("facts")
                    .order_by("code")
                ):
                    c = college.code
                    all_rows = list(college.facts.all())
                    live = published(all_rows)
                    for r in all_rows:
                        if r not in live:
                            problems[c].add("Review " + r.field)
                    for r in live:
                        if (
                            r.field != "Annual tuition"
                            or r.status != "verified"
                            or "go-ms-6-be-btech" not in r.source
                        ):
                            continue
                        problems[c].add("Check subsequent orders before payment")
                        for (code, branch), o in offers.items():
                            if code != c or (r.branch and r.branch != branch):
                                continue
                            old = rates.get((o.id, int(r.year)))
                            if not old:
                                fees.append(
                                    Fee(
                                        offering=o,
                                        year=int(r.year),
                                        source=r.source,
                                        verified_on=r.verified_on,
                                        amount=int(r.value),
                                    )
                                )
                            elif old.amount != int(r.value):
                                problems[c].add("Tuition conflict " + branch)
                    missing = [
                        f"Cutoffs {year}"
                        for year in ("2023", "2024", "2025")
                        if not any(
                            r.field == "Cutoff statement" and r.year == year
                            for r in live
                        )
                    ] + [
                        name
                        for name, _ in FIELDS
                        if not any(r.field == name for r in live)
                    ]
                    report.append(
                        [
                            start // 15 + 1,
                            c,
                            college.name,
                            len(live),
                            " | ".join(sorted(problems[c])),
                            " | ".join(missing),
                            " | ".join(sorted({r.source for r in all_rows})),
                        ]
                    )
                Fee.objects.bulk_create(fees, batch_size=300)
            self.stdout.write(
                f"Committed through {batch[-1]} - {len(new)} ranks, {len(fees)} rates"
            )
        if not options["report"]:
            return
        with options["report"].open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "batch",
                    "code",
                    "name",
                    "facts",
                    "manual_review",
                    "missing_fields",
                    "sources",
                ]
            )
            writer.writerows(report)
