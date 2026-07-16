from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
import datetime
from models import Base, Student, Course, Enrollment

DATABASE_URL = "mysql+pymysql://user:password@localhost/db_name"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class EnrollmentCreate(BaseModel):
    student_id: int
    course_id: int

@app.post("/enrollments", status_code=201)
def create_enrollment(data: EnrollmentCreate, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == data.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    if student.status != "ACTIVE":
        raise HTTPException(status_code=400, detail="Student is not ACTIVE")

    course = db.query(Course).filter(Course.id == data.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.status != "OPEN":
        raise HTTPException(status_code=400, detail="Course is not OPEN")

    exists = db.query(Enrollment).filter(
        Enrollment.student_id == data.student_id, 
        Enrollment.course_id == data.course_id
    ).first()
    if exists:
        raise HTTPException(status_code=400, detail="Student already enrolled in this course")

    current_count = db.query(Enrollment).filter(Enrollment.course_id == data.course_id).count()
    if current_count >= course.max_students:
        raise HTTPException(status_code=400, detail="Course is full")

    new_enrollment = Enrollment(student_id=data.student_id, course_id=data.course_id, enrolled_at=datetime.datetime.now())
    db.add(new_enrollment)
    db.commit()
    db.refresh(new_enrollment)
    return new_enrollment

@app.get("/students/{student_id}/courses")
def get_student_courses(student_id: int, db: Session = Depends(get_db)):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    enrollments = db.query(Enrollment).filter(Enrollment.student_id == student_id).all()
    courses = [enroll.course for enroll in enrollments]
    
    return {
        "student_id": student.id,
        "full_name": student.full_name,
        "courses": [{"id": c.id, "name": c.name} for c in courses]
    }