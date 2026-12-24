"""Import the supplied Zite sample. Run with Python 3.10 or later."""
import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from validate import check, show_averages

ROOT = Path(__file__).resolve().parent
HEADERS = ['student_name', 'email', 'class', 'teacher', 'exam', 'score']


def read_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.reader(source, strict=True)
        if [field.strip() for field in next(reader, [])] != HEADERS:
            raise ValueError('Missing or unexpected CSV headers')
        return list(reader)


def import_result(db, fields):
    name, email, group, teacher, exam, value = [s.strip() for s in fields]
    if not all((name, group, teacher, exam)):
        raise ValueError('Missing name, class, teacher or exam')
    notes = []
    if not email:
        notes.append('Missing email: review identity')
    elif email != email.lower():
        notes.append('Email lowercased')
    email = email.lower() or None

    if value.lower() == 'absent':
        score, status = None, 'absent'
        notes.append('Absence retained')
    elif value.isascii() and value.isdecimal():
        score, status = int(value), 'completed'
    else:
        raise ValueError('Expected a non-negative whole score or absent')

    # SQL equality never matches NULL. Never merge missing emails by name.
    student = db.execute('SELECT student_id, student_name FROM students WHERE email=?',
                         (email,)).fetchone()
    if student:
        student_id, old_name = student
        if name != old_name:
            raise ValueError('Same email but different names; review required')
    else:
        student_id = db.execute('INSERT INTO students(student_name, email) VALUES (?, ?)',
                                (name, email)).lastrowid

    db.execute('INSERT INTO teachers(teacher_name) VALUES (?) ON CONFLICT DO NOTHING',
               (teacher,))
    teacher_id = db.execute('SELECT teacher_id FROM teachers WHERE teacher_name=?',
                            (teacher,)).fetchone()[0]
    db.execute('INSERT INTO classes(class_name, teacher_id) VALUES (?, ?) ON CONFLICT DO NOTHING',
               (group, teacher_id))
    class_id, assigned = db.execute('SELECT class_id, teacher_id FROM classes WHERE class_name=?',
                                    (group,)).fetchone()
    if assigned != teacher_id:
        raise ValueError('Conflicting teachers for one class')

    db.execute('INSERT INTO exams(exam_name, class_id) VALUES (?, ?) ON CONFLICT DO NOTHING',
               (exam, class_id))
    exam_id = db.execute('SELECT exam_id FROM exams WHERE exam_name=? AND class_id=?',
                         (exam, class_id)).fetchone()[0]
    result = db.execute('''INSERT INTO exam_results(student_id, exam_id, score, status)
                           VALUES (?, ?, ?, ?)''', (student_id, exam_id, score, status))
    return result.lastrowid, '; '.join(notes)


def migrate(db, rows):
    db.execute('PRAGMA foreign_keys = ON')
    with db:  # Commit only after validation. Any exception rolls back the import.
        schema = (ROOT / 'sql/schema.sql').read_text(encoding='utf-8')
        db.executescript('BEGIN IMMEDIATE;\n' + schema)
        if db.execute('SELECT COUNT(*) FROM import_rows').fetchone()[0]:
            check(db, rows)  # Only an unchanged, valid snapshot can be reused.
            return 'Already imported; no changes'

        seen = {}
        for number, fields in enumerate(rows, 1):
            original = json.dumps(fields)
            if original in seen:
                result_id, first = seen[original]
                outcome, notes = 'duplicate', f'Matches row {first}'
            else:
                try:
                    result_id, notes = import_result(db, fields)
                except (ValueError, OverflowError, sqlite3.IntegrityError) as error:
                    raise ValueError(f'Data row {number}: {error}') from error
                seen[original] = result_id, number
                outcome = 'imported'
            db.execute('INSERT INTO import_rows VALUES (?, ?, ?, ?, ?)',
                       (number, original, result_id, outcome, notes))
        check(db, rows)
    return 'Imported and verified'


if __name__ == '__main__':
    try:
        data = read_rows(ROOT / 'data/students.csv')
        with closing(sqlite3.connect(ROOT / 'school.db')) as connection:
            print(migrate(connection, data))
            show_averages(connection)
    except (OSError, csv.Error, ValueError, sqlite3.Error) as error:
        raise SystemExit(f'Migration error: {error}')
