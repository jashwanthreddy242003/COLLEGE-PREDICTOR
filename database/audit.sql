SELECT e.name AS exam, c.year, r.name AS round_name, COUNT(*) AS records,
       SUM(c.closing_rank IS NULL) AS missing_ranks,
       SUM(f.id IS NULL) AS missing_fees, SUM(k.demo) AS demo_records
FROM core_cutoff c
JOIN core_exam e ON e.id=c.exam_id
JOIN core_round r ON r.id=c.round_id
JOIN core_offering o ON o.id=c.offering_id
JOIN core_college k ON k.id=o.college_id
LEFT JOIN core_fee f ON f.offering_id=o.id AND f.year=c.year
GROUP BY e.name, c.year, r.name;
