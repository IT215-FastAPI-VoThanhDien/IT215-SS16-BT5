from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship
from pydantic import BaseModel
from typing import List
from datetime import datetime
import enum

DATABASE_URL = "mysql+pymysql://username:123456@localhost:3306/workshop_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class StudentStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"

class WorkshopStatus(str, enum.Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"

class RegStatus(str, enum.Enum):
    REGISTERED = "REGISTERED"
    CANCELED = "CANCELED"

class Student(Base):
    __tablename__ = "students"
    
    id = Column(Integer, primary_key=True, index=True)
    student_code = Column(String(50), unique=True, index=True)
    full_name = Column(String(255))
    email = Column(String(255), unique=True, index=True)
    status = Column(String(50), default=StudentStatus.ACTIVE.value)

class Workshop(Base):
    __tablename__ = "workshops"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255))
    description = Column(String(1000))
    maximum_participants = Column(Integer)
    status = Column(String(50), default=WorkshopStatus.OPEN.value)
    start_time = Column(DateTime)

class Registration(Base):
    __tablename__ = "registrations"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    workshop_id = Column(Integer, ForeignKey("workshops.id"))
    registered_at = Column(DateTime, default=datetime.utcnow)
    status = Column(String(50), default=RegStatus.REGISTERED.value)

    student = relationship("Student")
    workshop = relationship("Workshop")

class StudentCreate(BaseModel):
    student_code: str
    full_name: str
    email: str

class StudentResponse(StudentCreate):
    id: int
    status: str

    model_config = {"from_attributes": True}

class WorkshopCreate(BaseModel):
    title: str
    description: str
    maximum_participants: int
    start_time: datetime

class WorkshopResponse(WorkshopCreate):
    id: int
    status: str

    model_config = {"from_attributes": True}

class RegistrationCreate(BaseModel):
    student_id: int
    workshop_id: int

class RegistrationResponse(BaseModel):
    id: int
    student_id: int
    workshop_id: int
    registered_at: datetime
    status: str

    model_config = {"from_attributes": True}

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/students", response_model=StudentResponse)
def create_student(student: StudentCreate, db: Session = Depends(get_db)):
    db_student = Student(**student.model_dump())
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return db_student

@app.get("/students", response_model=List[StudentResponse])
def get_students(db: Session = Depends(get_db)):
    return db.query(Student).all()

@app.post("/workshops", response_model=WorkshopResponse)
def create_workshop(workshop: WorkshopCreate, db: Session = Depends(get_db)):
    db_workshop = Workshop(**workshop.model_dump())
    db.add(db_workshop)
    db.commit()
    db.refresh(db_workshop)
    return db_workshop

@app.get("/workshops", response_model=List[WorkshopResponse])
def get_workshops(db: Session = Depends(get_db)):
    return db.query(Workshop).all()

@app.get("/workshops/{id}", response_model=WorkshopResponse)
def get_workshop(id: int, db: Session = Depends(get_db)):
    workshop = db.query(Workshop).filter(Workshop.id == id).first()
    if not workshop:
        raise HTTPException(status_code=404, detail="Workshop not found")
    return workshop

@app.post("/registrations", response_model=RegistrationResponse)
def create_registration(reg: RegistrationCreate, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == reg.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
        
    workshop = db.query(Workshop).filter(Workshop.id == reg.workshop_id).first()
    if not workshop:
        raise HTTPException(status_code=404, detail="Workshop not found")
        
    if workshop.status != WorkshopStatus.OPEN.value:
        raise HTTPException(status_code=400, detail="Workshop is closed")
        
    existing_reg = db.query(Registration).filter(
        Registration.student_id == reg.student_id,
        Registration.workshop_id == reg.workshop_id,
        Registration.status == RegStatus.REGISTERED.value
    ).first()
    if existing_reg:
        raise HTTPException(status_code=400, detail="Student already registered")
        
    current_participants = db.query(Registration).filter(
        Registration.workshop_id == reg.workshop_id,
        Registration.status == RegStatus.REGISTERED.value
    ).count()
    if current_participants >= workshop.maximum_participants:
        raise HTTPException(status_code=400, detail="Workshop is full")

    new_reg = Registration(student_id=reg.student_id, workshop_id=reg.workshop_id)
    db.add(new_reg)
    db.commit()
    db.refresh(new_reg)
    return new_reg

@app.get("/students/{id}/workshops", response_model=List[WorkshopResponse])
def get_student_workshops(id: int, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    workshops = db.query(Workshop).join(Registration).filter(
        Registration.student_id == id,
        Registration.status == RegStatus.REGISTERED.value
    ).all()
    return workshops

@app.get("/workshops/{id}/students", response_model=List[StudentResponse])
def get_workshop_students(id: int, db: Session = Depends(get_db)):
    workshop = db.query(Workshop).filter(Workshop.id == id).first()
    if not workshop:
        raise HTTPException(status_code=404, detail="Workshop not found")
        
    students = db.query(Student).join(Registration).filter(
        Registration.workshop_id == id,
        Registration.status == RegStatus.REGISTERED.value
    ).all()
    return students

@app.put("/registrations/{id}", response_model=RegistrationResponse)
def cancel_registration(id: int, db: Session = Depends(get_db)):
    reg = db.query(Registration).filter(Registration.id == id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registration not found")
        
    if reg.status == RegStatus.CANCELED.value:
        raise HTTPException(status_code=400, detail="Registration already canceled")
        
    reg.status = RegStatus.CANCELED.value
    db.commit()
    db.refresh(reg)
    return reg