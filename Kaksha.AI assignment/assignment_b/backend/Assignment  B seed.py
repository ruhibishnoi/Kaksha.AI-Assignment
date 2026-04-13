from datetime import datetime, timedelta
from random import Random
from sqlalchemy.orm import Session
from models import Assessment, SchoolConfig, Student, TeacherNote


def seed_database(db: Session):
    if db.query(Student).count() > 0:
        return

    rand = Random(42)
    students = [
        Student(name="Aarav Sharma", grade_level=8),
        Student(name="Diya Mehta", grade_level=8),
        Student(name="Kabir Singh", grade_level=9),
        Student(name="Myra Kapoor", grade_level=9),
        Student(name="Reyansh Verma", grade_level=10),
        Student(name="Anaya Gupta", grade_level=10),
    ]
    db.add_all(students)
    db.flush()

    base_date = datetime(2026, 4, 1, 9, 0, 0)
    subjects = ["Math", "Science", "English"]
    for student in students:
        for offset in range(6):
            for subject in subjects:
                db.add(
                    Assessment(
                        student_id=student.id,
                        subject=subject,
                        score=round(rand.uniform(55, 98), 1),
                        date=base_date + timedelta(days=offset),
                    )
                )

    notes = [
        TeacherNote(student_id=1, note_text="Shows strong progress in algebra when given step-wise prompts.", timestamp=base_date, dedupe_key="1:Shows strong progress in algebra when given step-wise prompts."),
        TeacherNote(student_id=1, note_text="Needs reminders to show working in word problems.", timestamp=base_date + timedelta(hours=2), dedupe_key="1:Needs reminders to show working in word problems."),
        TeacherNote(student_id=3, note_text="Participates actively in science discussions.", timestamp=base_date + timedelta(days=1), dedupe_key="3:Participates actively in science discussions."),
    ]
    db.add_all(notes)

    configs = [
        SchoolConfig(config_key="showExplorableExplanation", config_value="true"),
        SchoolConfig(config_key="enableNotes", config_value="true"),
        SchoolConfig(config_key="allowGradeFilter", config_value="true"),
        SchoolConfig(config_key="schoolName", config_value="Springfield Learning Academy"),
    ]
    db.add_all(configs)
    db.commit()
