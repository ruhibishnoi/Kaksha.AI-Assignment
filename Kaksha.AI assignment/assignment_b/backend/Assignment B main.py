from collections import defaultdict
from datetime import datetime
import hashlib
from typing import Generator, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine
from models import Assessment, SchoolConfig, Student, TeacherNote
from schemas import AssessmentOut, AssessmentsBySubject, StudentOut, TeacherNoteCreate, TeacherNoteOut
from seed import seed_database

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Teacher Dashboard API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.on_event("startup")
def startup_event():
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


@app.get("/students", response_model=list[StudentOut])
def list_students(
    name: Optional[str] = Query(None, description="Filter by partial student name"),
    grade_level: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    avg_subquery = (
        db.query(Assessment.student_id, func.round(func.avg(Assessment.score), 2).label("average_score"))
        .group_by(Assessment.student_id)
        .subquery()
    )

    query = (
        db.query(Student.id, Student.name, Student.grade_level, func.coalesce(avg_subquery.c.average_score, 0.0))
        .outerjoin(avg_subquery, Student.id == avg_subquery.c.student_id)
        .order_by(Student.name.asc())
    )

    if name:
        query = query.filter(Student.name.ilike(f"%{name}%"))
    if grade_level is not None:
        query = query.filter(Student.grade_level == grade_level)

    rows = query.all()
    return [
        StudentOut(id=row[0], name=row[1], grade_level=row[2], average_score=float(row[3]))
        for row in rows
    ]


@app.get("/students/{student_id}/assessments", response_model=list[AssessmentsBySubject])
def get_student_assessments(student_id: int, db: Session = Depends(get_db)):
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    assessments = (
        db.query(Assessment)
        .filter(Assessment.student_id == student_id)
        .order_by(Assessment.subject.asc(), Assessment.date.desc())
        .all()
    )

    grouped = defaultdict(list)
    for assessment in assessments:
        grouped[assessment.subject].append(AssessmentOut.model_validate(assessment))

    return [AssessmentsBySubject(subject=subject, assessments=items) for subject, items in grouped.items()]


@app.get("/students/{student_id}/notes", response_model=list[TeacherNoteOut])
def get_student_notes(student_id: int, db: Session = Depends(get_db)):
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    notes = (
        db.query(TeacherNote)
        .filter(TeacherNote.student_id == student_id)
        .order_by(TeacherNote.timestamp.desc())
        .all()
    )
    return notes


@app.post("/students/{student_id}/notes", response_model=TeacherNoteOut, status_code=status.HTTP_201_CREATED)
def add_note(student_id: int, payload: TeacherNoteCreate, db: Session = Depends(get_db)):
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    normalized_text = payload.note_text.strip()
    raw_key = f"{student_id}:{normalized_text.lower()}"
    dedupe_key = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    existing = db.query(TeacherNote).filter(TeacherNote.dedupe_key == dedupe_key).first()
    if existing:
        return existing

    note = TeacherNote(
        student_id=student_id,
        note_text=normalized_text,
        timestamp=datetime.utcnow(),
        dedupe_key=dedupe_key,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@app.get("/config")
def get_config(db: Session = Depends(get_db)):
    rows = db.query(SchoolConfig).order_by(SchoolConfig.config_key.asc()).all()
    return {row.config_key: row.config_value for row in rows}
