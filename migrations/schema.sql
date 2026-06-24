CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE universities (
  id          UUID    PRIMARY KEY DEFAULT gen_random_uuid(),
  name        TEXT    NOT NULL,
  short_label TEXT
);

CREATE TABLE groups (
  id            UUID  PRIMARY KEY DEFAULT gen_random_uuid(),
  name          TEXT  NOT NULL,
  university_id UUID  NOT NULL REFERENCES universities(id),
  invite_code   TEXT  UNIQUE NOT NULL,
  member_limit  INT   NOT NULL DEFAULT 20
);

CREATE TABLE students (
  id            UUID  PRIMARY KEY DEFAULT gen_random_uuid(),
  name          TEXT  NOT NULL,
  email         TEXT  UNIQUE NOT NULL,
  password_hash TEXT  NOT NULL,
  group_id      UUID  REFERENCES groups(id),
  push_token    TEXT
);

CREATE TABLE courses (
  id             UUID    PRIMARY KEY DEFAULT gen_random_uuid(),
  short_label    TEXT    NOT NULL,
  name           TEXT    NOT NULL,
  teacher        TEXT    NOT NULL,
  location       TEXT    NOT NULL,
  latitude       FLOAT8  NOT NULL,
  longitude      FLOAT8  NOT NULL,
  radius_meters  INT     NOT NULL DEFAULT 100,
  university_id  UUID    NOT NULL REFERENCES universities(id)
);

CREATE TABLE course_schedules (
  id        UUID  PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id UUID  NOT NULL REFERENCES courses(id),
  day       TEXT  NOT NULL CHECK (day IN (
              'MONDAY','TUESDAY','WEDNESDAY','THURSDAY',
              'FRIDAY','SATURDAY','SUNDAY'
            )),
  starts_at TIME  NOT NULL,
  ends_at   TIME
);

CREATE TABLE group_courses (
  group_id  UUID NOT NULL REFERENCES groups(id),
  course_id UUID NOT NULL REFERENCES courses(id),
  PRIMARY KEY (group_id, course_id)
);

CREATE TABLE class_sessions (
  id          UUID  PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id   UUID  NOT NULL REFERENCES courses(id),
  schedule_id UUID  NOT NULL REFERENCES course_schedules(id),
  date        DATE  NOT NULL,
  UNIQUE (course_id, date)
);

CREATE TABLE attendance_records (
  id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id UUID        NOT NULL REFERENCES students(id),
  session_id UUID        NOT NULL REFERENCES class_sessions(id),
  status     TEXT        NOT NULL CHECK (status IN ('PRESENT','ABSENT','LATE')),
  marked_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (student_id, session_id)
);

CREATE TABLE checkin_photos (
  id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
  class_id      UUID        NOT NULL REFERENCES class_sessions(id),
  student_id    UUID        NOT NULL REFERENCES students(id),
  photo_uri     TEXT        NOT NULL,
  submitted_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  status        TEXT        NOT NULL DEFAULT 'PENDING'
                CHECK (status IN ('PENDING','APPROVED','REJECTED')),
  points_earned INT         NOT NULL DEFAULT 0,
  UNIQUE (student_id, class_id)
);
