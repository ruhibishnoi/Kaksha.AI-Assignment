from datetime import datetime
from typing import List
from pydantic import BaseModel, Field


class StudentOut(BaseModel):
    id: int
    name: str
    grade_level: int
    average_score: float

    class Config:
        from_attributes = True


class AssessmentOut(BaseModel):
    id: int
    subject: str
    score: float
    date: datetime

    class Config:
        from_attributes = True


class AssessmentsBySubject(BaseModel):
    subject: str
    assessments: List[AssessmentOut]


class TeacherNoteOut(BaseModel):
    id: int
    student_id: int
    note_text: str
    timestamp: datetime

    class Config:
        from_attributes = True


class TeacherNoteCreate(BaseModel):
    note_text: str = Field(min_length=1, max_length=500)


class ConfigOut(BaseModel):
    __root__: dict[str, str]
