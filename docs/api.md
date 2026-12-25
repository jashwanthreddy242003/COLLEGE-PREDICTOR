# REST API

All endpoints use JSON under /api/ with trailing slashes. For private calls send `Authorization: Bearer <access>`. List endpoints accept ?page=1 and return count, next, previous and results with 12 rows per page. Validation errors return HTTP 400 with field messages. Expect 401 for invalid sessions, 403 for denied permissions, 404 for missing objects and 429 for throttling.

| Method and path | Inputs and behaviour |
| --- | --- |
| POST register/ | username and password. Creates a student and profile. |
| POST login/ | username and password. Returns access and refresh. |
| POST refresh/ | refresh. Replace both tokens after rotation. |
| POST logout/ | refresh. Revokes refresh token. Access expires after 15 minutes. |
| GET, PATCH me/ | Private profile. Update district. |
| GET options/ | Exam, category, round, branch, district, gender, locality, years and demo flag. |
| GET colleges/ | Optional search by name, code or city. Exact district, branch and exam filters. |
| GET colleges/{id}/ | College, affiliation, offerings, branches and sourced annual fees. |
| GET cutoffs/ | Optional college ID as college query parameter. |
| GET compare/?id=1&id=2 | Two or three distinct college IDs. |
| POST predict/?page=1 | See example below. |
| GET history/ | Private criteria, match counts and timestamps. |
| GET saved/ | Private shortlist. |
| PUT, DELETE saved/{id}/ | Add or remove college by ID. Returns 204. |
| POST contact/ | email and message, up to 2,000 characters. |

## Example prediction

```json
{
  "exam":"TG EAPCET", "year":2026, "rank":12000,
  "category":"OC", "gender":"Female", "locality":"Local",
  "round":"Round 1", "district":"Hyderabad",
  "branch":"Computer Science and Engineering", "max_fee":90000
}
```

Omit optional district, branch and max_fee to remove those filters. The service matches the previous year exactly. A budget excludes missing fees. The response includes year, count, missing (blank closing ranks before fee filtering) and results with college metadata, branch, closing_rank, fee, sources and chance. A missing group yields no rows. The service never substitutes another group or year.

Safe means rank × 10 ≤ closing rank × 8. Moderate covers remaining ranks through the closing rank. Ambitious covers every rank above the closing rank, including large gaps. These are uncalibrated historical comparisons. No allotment or eligibility is promised. The first page records a history event. Anonymous events retain only exam and year alongside timestamp and count. Reopening page one counts as another submission.
