CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY,
    student_name TEXT NOT NULL,
    email TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS teachers (
    teacher_id INTEGER PRIMARY KEY,
    teacher_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS classes (
    class_id INTEGER PRIMARY KEY,
    class_name TEXT NOT NULL UNIQUE,
    teacher_id INTEGER NOT NULL REFERENCES teachers(teacher_id)
);

CREATE TABLE IF NOT EXISTS exams (
    exam_id INTEGER PRIMARY KEY,
    exam_name TEXT NOT NULL,
    class_id INTEGER NOT NULL REFERENCES classes(class_id),
    UNIQUE (class_id, exam_name)
);

CREATE TABLE IF NOT EXISTS exam_results (
    result_id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(student_id),
    exam_id INTEGER NOT NULL REFERENCES exams(exam_id),
    score INTEGER,
    status TEXT NOT NULL,
    UNIQUE (student_id, exam_id),
    CHECK ((status = 'completed' AND typeof(score) = 'integer')
        OR (status = 'absent' AND score IS NULL))
);

-- Multiple source rows may point to one result, without losing the originals.
CREATE TABLE IF NOT EXISTS import_rows (
    row_number INTEGER PRIMARY KEY,
    original_fields TEXT NOT NULL,
    result_id INTEGER NOT NULL REFERENCES exam_results(result_id),
    outcome TEXT NOT NULL CHECK (outcome IN ('imported', 'duplicate')),
    notes TEXT NOT NULL
);
