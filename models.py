from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Registration(Base):
    __tablename__ = "registrations"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    workshop_id = Column(Integer, ForeignKey("workshops.id"), nullable=False)
    registered_at = Column(DateTime, default=datetime.now())

    student = relationship("Student", back_populates="registration_details")
    workshop = relationship("Workshop", back_populates="registration_details")

class Student(Base):
    __tablename__ = "students"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    student_code = Column(String(20), unique=True, nullable=False)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)

    registration_details = relationship("Registration", back_populates="student", cascade="all, delete-orphan")
    
    workshops = relationship("Workshop", secondary="registrations", back_populates="students", viewonly=True)

class Workshop(Base):
    __tablename__ = "workshops"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(150), nullable=False)
    maximum_participants = Column(Integer, nullable=False)

    registration_details = relationship("Registration", back_populates="workshop", cascade="all, delete-orphan")
    
    students = relationship("Student", secondary="registrations", back_populates="workshops", viewonly=True)