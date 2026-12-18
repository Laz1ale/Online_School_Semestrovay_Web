import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Path
from fastapi import UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, Field, ValidationError
from typing import Literal

from app.database import get_db
from app.models import User, Course, Subject, Lesson, Enrollment
from app.schemas import CourseCreating
from app.dependencies import check_admin_rights

router = APIRouter(prefix="/admin", tags=["Admin"])


class LessonCreate(BaseModel):
    course_id: int = Field(gt=0)
    name: str = Field(min_length=3, max_length=100)
    content: str = Field(min_length=1)
    order_num: int = Field(gt=0, le=32767)


class LessonUpdate(LessonCreate):
    pass


class EnrollmentStatusUpdate(BaseModel):
    status: Literal["active", "completed", "cancelled"]


@router.get("/students")
def get_students(
        admin: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    students = db.scalars(
        select(User).where(
            User.role == "student",
            User.is_deleted == False
        )
    ).all()

    return [
        {
            "user_id": student.user_id,
            "name": student.name,
            "login": student.login,
            "class_num": student.class_num,
            "is_created": student.is_created
        }
        for student in students
    ]


@router.get("/enrollments")
def get_enrollments(
        admin: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    enrollments = db.execute(
        select(Enrollment, User, Course)
        .join(User, Enrollment.user_id == User.user_id)
        .join(Course, Enrollment.course_id == Course.course_id)
    ).all()

    return [
        {
            "enrollment_id": enrollment.enrollment_id,
            "student_name": user.name,
            "course_name": course.name,
            "status": enrollment.status,
            "enrolled_at": enrollment.enrolled_at
        }
        for enrollment, user, course in enrollments
    ]


@router.put("/enrollments/{enrollment_id}")
def update_enrollment(
        data: EnrollmentStatusUpdate,
        enrollment_id: int = Path(gt=0),
        admin: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    enrollment = db.get(Enrollment, enrollment_id)

    if enrollment is None:
        raise HTTPException(
            status_code=404,
            detail="Enrollment not found."
        )

    if data.status == "active":
        course = db.get(Course, enrollment.course_id)
        student = db.get(User, enrollment.user_id)

        if (
            course is None
            or course.is_deleted
            or course.status != "active"
            or student is None
            or student.is_deleted
            or student.role != "student"
        ):
            raise HTTPException(
                status_code=409,
                detail="Enrollment cannot be activated."
            )

    enrollment.status = data.status

    db.commit()

    return {
        "message": "Статус записи успешно изменён",
        "enrollment_id": enrollment_id,
        "status": data.status
    }


@router.get("/subjects")
def get_subjects(
        admin: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    return db.scalars(
        select(Subject).where(
            Subject.is_deleted == False
        )
    ).all()


@router.get("/courses/{course_id}/lessons")
def get_lessons(
        course_id: int = Path(gt=0),
        admin: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    return db.scalars(
        select(Lesson).where(
            Lesson.course_id == course_id,
            Lesson.is_deleted == False
        ).order_by(Lesson.order_num)
    ).all()


@router.post("/lessons", status_code=201)
def create_lesson(
        data: LessonCreate,
        admin: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    course = db.get(Course, data.course_id)

    if course is None or course.is_deleted:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    lesson = Lesson(
        course_id=data.course_id,
        name=data.name,
        content=data.content,
        order_num=data.order_num
    )

    db.add(lesson)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Lesson order already exists or data conflicts."
        )

    db.refresh(lesson)

    return {
        "message": "Урок успешно создан",
        "lesson_id": lesson.lesson_id
    }


@router.put("/lessons/{lesson_id}")
def update_lesson(
        data: LessonUpdate,
        lesson_id: int = Path(gt=0),
        admin: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    lesson = db.get(Lesson, lesson_id)

    if lesson is None or lesson.is_deleted:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found."
        )

    course = db.get(Course, data.course_id)

    if course is None or course.is_deleted:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    lesson.course_id = data.course_id
    lesson.name = data.name
    lesson.content = data.content
    lesson.order_num = data.order_num

    try:
        db.commit()
    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Lesson order already exists or data conflicts."
        )

    return {
        "message": "Урок успешно обновлён",
        "lesson_id": lesson_id
    }


@router.delete("/lessons/{lesson_id}")
def delete_lesson(
        lesson_id: int = Path(gt=0),
        admin: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    lesson = db.get(Lesson, lesson_id)

    if lesson is None or lesson.is_deleted:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found."
        )

    lesson.is_deleted = True

    db.commit()

    return {
        "message": "Урок успешно удалён",
        "lesson_id": lesson_id
    }


@router.post("/import-courses")
async def import_courses(
        file: UploadFile = File(...),
        admin: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are allowed."
        )

    contents = await file.read(2 * 1024 * 1024 + 1)

    if len(contents) > 2 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="File is too large."
        )

    try:
        decoded = contents.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="CSV file must use UTF-8 encoding."
        )

    reader = csv.DictReader(io.StringIO(decoded))

    required_columns = {
        "name",
        "subject_id",
        "description",
        "price",
        "status"
    }

    if not reader.fieldnames or not required_columns.issubset(reader.fieldnames):
        raise HTTPException(
            status_code=400,
            detail="Invalid CSV columns."
        )

    imported = 0
    errors = []

    for row_number, row in enumerate(reader, start=2):
        try:
            data = CourseCreating(**row)
        except ValidationError:
            errors.append({
                "row": row_number,
                "error": "Invalid course data."
            })
            continue

        subject = db.get(Subject, data.subject_id)

        if subject is None or subject.is_deleted:
            errors.append({
                "row": row_number,
                "error": "Subject not found."
            })
            continue

        course = Course(
            name=data.name,
            subject_id=data.subject_id,
            description=data.description,
            price=data.price,
            status=data.status
        )

        db.add(course)
        imported += 1

    try:
        db.commit()
    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Database integrity error."
        )

    return {
        "message": "Импорт завершён",
        "imported": imported,
        "errors": errors
    }