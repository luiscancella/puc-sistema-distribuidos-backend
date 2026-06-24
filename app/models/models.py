import uuid
from sqlalchemy import (
    UUID, Boolean, CheckConstraint, Column, Date, DateTime,
    Float, ForeignKey, Integer, String, Time, UniqueConstraint, text,
)
from sqlalchemy.orm import relationship
from ..database import Base


def _uuid():
    return str(uuid.uuid4())


class University(Base):
    __tablename__ = "universities"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    short_label = Column(String)
    groups = relationship("Group", back_populates="university")
    courses = relationship("Course", back_populates="university")


class Group(Base):
    __tablename__ = "groups"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    invite_code = Column(String, unique=True, nullable=False)
    member_limit = Column(Integer, nullable=False, default=20)
    university = relationship("University", back_populates="groups")
    students = relationship("Student", back_populates="group")
    group_courses = relationship("GroupCourse", back_populates="group")


class Student(Base):
    __tablename__ = "students"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    group_id = Column(UUID(as_uuid=True), ForeignKey("groups.id"), nullable=True)
    push_token = Column(String, nullable=True)
    group = relationship("Group", back_populates="students")
    attendance_records = relationship("AttendanceRecord", back_populates="student")
    checkin_photos = relationship("CheckInPhoto", back_populates="student")


class Course(Base):
    __tablename__ = "courses"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    short_label = Column(String, nullable=False)
    name = Column(String, nullable=False)
    teacher = Column(String, nullable=False)
    location = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    radius_meters = Column(Integer, nullable=False, default=100)
    university_id = Column(UUID(as_uuid=True), ForeignKey("universities.id"), nullable=False)
    university = relationship("University", back_populates="courses")
    schedules = relationship("CourseSchedule", back_populates="course")
    group_courses = relationship("GroupCourse", back_populates="course")
    class_sessions = relationship("ClassSession", back_populates="course")


class CourseSchedule(Base):
    __tablename__ = "course_schedules"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    day = Column(String, nullable=False)
    starts_at = Column(Time, nullable=False)
    ends_at = Column(Time, nullable=True)
    course = relationship("Course", back_populates="schedules")
    class_sessions = relationship("ClassSession", back_populates="schedule")


class GroupCourse(Base):
    __tablename__ = "group_courses"
    group_id = Column(UUID(as_uuid=True), ForeignKey("groups.id"), primary_key=True)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), primary_key=True)
    group = relationship("Group", back_populates="group_courses")
    course = relationship("Course", back_populates="group_courses")


class ClassSession(Base):
    __tablename__ = "class_sessions"
    __table_args__ = (UniqueConstraint("course_id", "date"),)
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    course_id = Column(UUID(as_uuid=True), ForeignKey("courses.id"), nullable=False)
    schedule_id = Column(UUID(as_uuid=True), ForeignKey("course_schedules.id"), nullable=False)
    date = Column(Date, nullable=False)
    course = relationship("Course", back_populates="class_sessions")
    schedule = relationship("CourseSchedule", back_populates="class_sessions")
    attendance_records = relationship("AttendanceRecord", back_populates="session")
    checkin_photos = relationship("CheckInPhoto", back_populates="class_session")


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    __table_args__ = (UniqueConstraint("student_id", "session_id"),)
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    session_id = Column(UUID(as_uuid=True), ForeignKey("class_sessions.id"), nullable=False)
    status = Column(String, nullable=False)
    marked_at = Column(DateTime(timezone=True), server_default=text("now()"))
    student = relationship("Student", back_populates="attendance_records")
    session = relationship("ClassSession", back_populates="attendance_records")


class CheckInPhoto(Base):
    __tablename__ = "checkin_photos"
    __table_args__ = (UniqueConstraint("student_id", "class_id"),)
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    class_id = Column(UUID(as_uuid=True), ForeignKey("class_sessions.id"), nullable=False)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    photo_uri = Column(String, nullable=False)
    submitted_at = Column(DateTime(timezone=True), server_default=text("now()"))
    status = Column(String, nullable=False, default="PENDING")
    points_earned = Column(Integer, nullable=False, default=0)
    student = relationship("Student", back_populates="checkin_photos")
    class_session = relationship("ClassSession", back_populates="checkin_photos")
