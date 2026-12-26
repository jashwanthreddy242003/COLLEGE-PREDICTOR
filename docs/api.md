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
| GET cutoffs/ | Filter by college ID with college, exact branch name with branch and Male or Female with gender. Omit filters to show all. |
| GET compare/?id=1&id=2 | Two to four distinct college IDs. |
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

## Combined SC display

Student options expose one SC selection. SC and the three SC subgroup rows are grouped before pagination for each exam, year, round, offering, locality and gender. For SC, closing_rank and closing_rank_max are the lowest and highest available closing ranks. Blank ranks do not contribute to the range. If all are blank the table displays N/A and the predictor excludes that programme. The label uses the lower endpoint as a conservative comparison. Individual subgroup cutoffs can differ. Source records stay distinct in admin and imports. Historical criteria are displayed under SC, with their original recorded counts.

## Closing rank sorting

Predictions default to closing ranks greater than or equal to the submitted rank, lowest first. For combined SC the lower endpoint must meet the threshold. Add `"include_ambitious": true` to the prediction body to include lower closing ranks too.

GET cutoffs/ and POST predict/ accept the query parameter rank_order=asc or rank_order=desc. Sorting precedes pagination, uses the lower endpoint for combined SC ranks, and keeps absent ranks last in the historical table. Explicit sort requests reorder results without adding history events.
