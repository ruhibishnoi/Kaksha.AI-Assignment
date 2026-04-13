from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship
from database import Base


class Student(Base):
    __tablename__ = "students"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    grade_level = Column(Integer, nullable=False, index=True)

    assessments = relationship("Assessment", back_populates="student", cascade="all, delete-orphan")
    notes = relationship("TeacherNote", back_populates="student", cascade="all, delete-orphan")


class Assessment(Base):
    __tablename__ = "assessments"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    subject = Column(String, nullable=False, index=True)
    score = Column(Float, nullable=False)
    date = Column(DateTime, nullable=False, index=True)

    student = relationship("Student", back_populates="assessments")


class TeacherNote(Base):
    __tablename__ = "teacher_notes"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    note_text = Column(String, nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    dedupe_key = Column(String, nullable=False, unique=True, index=True)

    student = relationship("Student", back_populates="notes")


class SchoolConfig(Base):
    __tablename__ = "school_config"
    id = Column(Integer, primary_key=True, index=True)
    config_key = Column(String, nullable=False, unique=True, index=True)
    config_value = Column(String, nullable=False)
