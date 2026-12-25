# Local verification

Windows, Python 3.12.13, Django 5.2.20, PyMySQL 1.2.4, MySQL 8.0.46, Node 24.20 and Vite 7.3.8.

- Initial migrations applied. No pending model changes.
- Demo command imported 192 synthetic records for six colleges and two exams.
- All 11 Django tests passed in a separate MySQL test schema. Coverage includes registration and JWT logout, private records, saved relationships, API reads, comparison, contact, rank validation and classification boundaries, branch/category/budget filters, missing data, import rollback, XLSX and administrator permissions.
- Ruff checks and the Vite production build passed. Vite ignored React Router's module-level use client directives while bundling.
- Browser walkthrough confirmed the desktop and mobile homepage and six matches across all three tiers at demo rank 12000. The mobile check covered layout only.
- Deployment checks pass with production HTTPS settings including subdomain and preload enabled. Leaving those two flags disabled triggers Django W005 and W021. Review domain ownership before enabling them.
- Docker Compose, mysqlclient, remote CI and cloud deployment were not executed here. No official cutoffs were supplied or validated. No load testing or independent security audit was performed.
