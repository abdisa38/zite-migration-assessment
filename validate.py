"""Independent expected values for the six fictional source rows, in file order."""
import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MATHS = ('Maths A', 'Mr Demo', 'Algebra 1')
SCIENCE = ('Science B', 'Ms Sample', 'Cells')
EXPECTED = [
    ('Amy Test', 'amy@example.com', *MATHS, 78, 'completed', 'imported'),
    ('Ben Test', 'ben@example.com', *MATHS, 64, 'completed', 'imported'),
    ('Ben Test', 'ben@example.com', *MATHS, 64, 'completed', 'duplicate'),
    ('Amy Test', 'amy@example.com', *SCIENCE, 85, 'completed', 'imported'),
    ('Cara Test', None, *SCIENCE, 91, 'completed', 'imported'),
    ('Dan Test', 'dan@example.com', *SCIENCE, None, 'absent', 'imported'),
]


def averages(db):
    query = (ROOT / 'sql/average_scores.sql').read_text(encoding='utf-8')
    return db.execute(query).fetchall()


def show_averages(db):
    for exam, group, count, average in averages(db):
        print(f'{exam} ({group}): {average:.2f} from {count} scores')


def check(db, rows):
    raw = db.execute('SELECT row_number, original_fields FROM import_rows ORDER BY row_number')
    if [(n, json.loads(text)) for n, text in raw] != list(enumerate(rows, 1)):
        raise ValueError('CSV and stored snapshot differ; review before reimporting')
    actual = db.execute('''
        SELECT s.student_name, s.email, c.class_name, t.teacher_name, e.exam_name,
               r.score, r.status, i.outcome
        FROM import_rows i
        JOIN exam_results r ON i.result_id = r.result_id
        JOIN students s ON r.student_id = s.student_id
        JOIN exams e ON r.exam_id = e.exam_id
        JOIN classes c ON e.class_id = c.class_id
        JOIN teachers t ON c.teacher_id = t.teacher_id
        ORDER BY i.row_number
    ''').fetchall()
    if actual != EXPECTED:
        raise ValueError('A row does not match the expected sample result')
    counts = {'students': 4, 'teachers': 2, 'classes': 2, 'exams': 2, 'exam_results': 5}
    for table, expected in counts.items():
        if db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] != expected:
            raise ValueError(f'Incorrect record count in {table}')
    if db.execute('SELECT SUM(score) FROM exam_results').fetchone()[0] != 318:
        raise ValueError('Incorrect score total')
    if averages(db) != [('Algebra 1', 'Maths A', 2, 71), ('Cells', 'Science B', 2, 88)]:
        raise ValueError('Incorrect averages')
    if db.execute('PRAGMA foreign_key_check').fetchall():
        raise ValueError('Broken relationships')
    if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
        raise ValueError('SQLite integrity check failed')
    print('PASS: 6 source rows = 5 results + 1 duplicate; 4 students; 1 absence; score total 318')


if __name__ == '__main__':
    try:
        with (ROOT / 'data/students.csv').open(encoding='utf-8-sig', newline='') as source:
            reader = csv.reader(source, strict=True)
            next(reader, None)
            data = list(reader)
        uri = (ROOT / 'school.db').as_uri() + '?mode=ro'
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            check(connection, data)
            show_averages(connection)
    except (OSError, csv.Error, ValueError, sqlite3.Error) as error:
        raise SystemExit(f'Validation error: {error}')
