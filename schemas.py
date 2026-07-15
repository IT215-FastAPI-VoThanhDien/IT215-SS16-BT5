from pydantic import BaseModel, ConfigDict, Field
from typing import List

class RegistrationCreate(BaseModel):
    student_id: int
    workshop_id: int

class WorkshopBase(BaseModel):
    id: int
    title: str

    model_config = ConfigDict(from_attributes=True)

class StudentBase(BaseModel):
    id: int
    full_name: str

    model_config = ConfigDict(from_attributes=True)

class StudentWorkshopsResponse(BaseModel):
    student_id: int = Field(alias='id')
    full_name: str
    workshops: List[WorkshopBase] = []

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

class WorkshopStudentsResponse(BaseModel):
    workshop_id: int = Field(alias='id')
    title: str
    students: List[StudentBase] = []

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)