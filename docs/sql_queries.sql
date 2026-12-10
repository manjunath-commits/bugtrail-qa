-- SQL checks a tester can run on bugtrail.db

-- 1. Open bugs, most severe first (CASE)
SELECT id, title, severity, status FROM bugs WHERE status <> 'Closed'
ORDER BY CASE severity WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END;

-- 2. Number of bugs for each severity (GROUP BY)
SELECT severity, COUNT(*) AS total FROM bugs GROUP BY severity;

-- 3. Every user and how many bugs they reported, including zero (LEFT JOIN)
SELECT u.username, COUNT(b.id) AS reported FROM users u
LEFT JOIN bugs b ON b.reported_by = u.id GROUP BY u.id;

-- 4. Bugs reopened more than once (HAVING)
SELECT bug_id, COUNT(*) AS times FROM history WHERE new_status = 'Reopened'
GROUP BY bug_id HAVING COUNT(*) > 1;

-- 5. Data check: bugs with no history. This should return no rows (NOT EXISTS)
SELECT b.id FROM bugs b WHERE NOT EXISTS (SELECT 1 FROM history h WHERE h.bug_id = b.id);

-- 6. Possible duplicate bugs (self join)
SELECT a.id, b.id AS duplicate_id, a.title FROM bugs a
JOIN bugs b ON a.id < b.id AND lower(a.title) = lower(b.title);
