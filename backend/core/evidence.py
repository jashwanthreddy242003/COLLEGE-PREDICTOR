from collections import defaultdict
from datetime import datetime

from django.core.exceptions import ValidationError
from django.db import transaction

from .imports import read_rows
from .models import College, CollegeFact

HEADER = ["code", "field", "branch", "year", "value", "status", "source", "verified_on"]


def group_key(row):
    return row.college_id, row.field, row.branch, row.year


def conflicts(rows):
    groups = defaultdict(set)
    for row in rows:
        if row.status != "review" and row.field != "Cutoff statement":
            groups[group_key(row)].add((row.status, row.value))
    return {key for key, values in groups.items() if len(values) > 1}


def published(rows):
    blocked = conflicts(rows)
    return [r for r in rows if r.status != "review" and group_key(r) not in blocked]


def read_facts(file):
    rows = read_rows(file, HEADER)
    if list(next(rows, ())) != HEADER:
        raise ValueError("Incorrect headers.")
    colleges = {c.code: c for c in College.objects.all()}
    facts = []
    for n, row in enumerate(rows, 2):
        try:
            if n > 10001:
                raise ValueError("Limit is 10,000 facts")
            code, field, branch, year, value, status, source, checked = [
                str(x if x is not None else "").strip() for x in row
            ]
            if code not in colleges:
                raise ValueError("Unknown college")
            fact = CollegeFact(
                college=colleges[code],
                field=field,
                branch=branch.upper(),
                year=year,
                value=value,
                status=status,
                source=source,
                verified_on=datetime.fromisoformat(checked).date(),
            )
            fact.full_clean(exclude=["college"], validate_unique=False)
            facts.append(fact)
        except (ValueError, ValidationError) as e:
            raise ValueError(f"Row {n} • {e}") from e
    return facts


@transaction.atomic
def insert_facts(facts):
    ids = {f.college_id for f in facts}
    list(College.objects.select_for_update().filter(pk__in=ids).order_by("pk"))
    existing = list(CollegeFact.objects.filter(college_id__in=ids))
    known = {(group_key(r), r.source): r for r in existing}
    new = []
    for r in facts:
        key = group_key(r), r.source
        old = known.get(key)
        if old:
            if (old.value, old.status) != (r.value, r.status):
                raise ValueError(
                    f"{r.college.code} • {r.field} differs at the same source. Review in admin."
                )
            continue
        known[key] = r
        new.append(r)
    blocked = conflicts(existing + new)
    for r in new:
        if group_key(r) in blocked:
            r.status = "review"
    CollegeFact.objects.bulk_create(new, batch_size=250)
    return len(new)
