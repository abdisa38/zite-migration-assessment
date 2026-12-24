# CanisAI | Student results migration

Fictional six-row assessment only. Python 3.10+ with SQLite 3.24+; standard library only. No server, credentials or pip packages required.

## Run on Windows

Extract the ZIP. Open PowerShell in the folder containing `migrate.py` and run:

```powershell
py -3 migrate.py
py -3 validate.py
```

If the Python launcher is unavailable, use `python` instead of `py -3`. On macOS/Linux use `python3`.

1. `migrate.py` reads `data/students.csv`, creates `school.db` with `sql/schema.sql` and checks the import before committing. A failed import rolls back. Running it again verifies the existing snapshot rather than reloading it. Changed rows or ordering require review; use a separate folder for a fresh test.
2. `validate.py` rechecks the database read-only. It compares original CSV field values and row numbers, joins every result back to its student, exam, class and teacher, and compares those records with hand-checked expectations. It checks counts, totals, averages, foreign keys and SQLite integrity. These expectations are specific to this sample, not a general production validator.
3. Both commands run `sql/average_scores.sql`. To inspect manually, open `school.db` in DB Browser for SQLite and run that file under Execute SQL. See `import_rows` for the original fields (JSON), outcome and notes. Row numbers exclude the header.

## Expected results

6 source rows = 5 distinct results + 1 exact duplicate. 4 students, 2 teachers, 2 classes, 2 exams. Four completed scores total 318; one absence.

| Exam | Class | Scored | Average |
|---|---|---:|---:|
| Algebra 1 | Maths A | 2 | 71.00 |
| Cells | Science B | 2 | 88.00 |

The sample assumes unique teacher and class names, one teacher per class, one exam per title within a class, one result per student per exam and non-negative whole marks. Conflicting records stop the import. See `migration_notes.pdf` for the decisions and live migration plan.

## AI disclosure

AI disclosure: I used codex assistance for Python and SQL, validation and documentation. I personally ran the
project locally and checked the migration results against the supplied data.
