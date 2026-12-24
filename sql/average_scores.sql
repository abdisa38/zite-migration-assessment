-- AVG and COUNT(score) both ignore NULL absences but include genuine zeros.
SELECT e.exam_name, c.class_name, COUNT(r.score) AS scored,
       ROUND(AVG(r.score), 2) AS average_score
FROM exams AS e
JOIN classes AS c ON c.class_id = e.class_id
LEFT JOIN exam_results AS r ON r.exam_id = e.exam_id
GROUP BY e.exam_id, e.exam_name, c.class_name
ORDER BY e.exam_name, c.class_name;
