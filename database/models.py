"""
Pydantic data models and enums for the Student Study Planner.
"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class TopicStatus(str, Enum):
    NOT_STARTED = "Not Started"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class AssignmentPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    URGENT = "Urgent"


class AssignmentStatus(str, Enum):
    PENDING = "Pending"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class SessionStatus(str, Enum):
    SCHEDULED = "Scheduled"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"
    MISSED = "Missed"


class Subject(BaseModel):
    id: int
    name: str
    code: str
    description: str = ""
    is_archived: bool = False
    created_at: str
    updated_at: str


class Topic(BaseModel):
    id: int
    subject_id: int
    name: str
    estimated_minutes: int = Field(gt=0)
    status: TopicStatus = TopicStatus.NOT_STARTED
    display_order: int = Field(ge=1)
    created_at: str
    updated_at: str


class Assignment(BaseModel):
    id: int
    subject_id: int
    title: str
    description: str = ""
    deadline: str
    priority: AssignmentPriority = AssignmentPriority.MEDIUM
    status: AssignmentStatus = AssignmentStatus.PENDING
    created_at: str
    updated_at: str


class Examination(BaseModel):
    id: int
    subject_id: int
    name: str
    exam_type: str = "Final"
    exam_date: str
    notes: str = ""
    created_at: str
    updated_at: str


class StudySession(BaseModel):
    id: int
    subject_id: int
    topic_id: Optional[int] = None
    title: str
    scheduled_start: str
    duration_minutes: int = Field(gt=0)
    actual_minutes: Optional[int] = Field(default=None, ge=0)
    status: SessionStatus = SessionStatus.SCHEDULED
    notes: str = ""
    created_at: str
    updated_at: str
