from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import get_db
from app.models import Course, Subject, User
from app.schemas import CourseCreating, CourseUpdate
from app.dependencies import check_admin_rights

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get("")
def get_courses(db: Session = Depends(get_db)):
    courses = db.scalars(
        select(Course).where(
            Course.is_deleted == False,
            Course.status == "active"
        )
    ).all()

    return courses


@router.get("/admin/all")
def get_all_courses(
        user: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    courses = db.scalars(
        select(Course).where(Course.is_deleted == False)
    ).all()

    return courses


@router.get("/{course_id}")
def get_course(
        course_id: int = Path(gt=0),
        db: Session = Depends(get_db)
):
    course = db.scalar(
        select(Course).where(
            Course.course_id == course_id,
            Course.is_deleted == False,
            Course.status == "active"
        )
    )

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    return course


@router.post("", status_code=201)
def create_course(
        data: CourseCreating,
        user: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    subject = db.scalar(
        select(Subject).where(
            Subject.subject_id == data.subject_id,
            Subject.is_deleted == False
        )
    )

    if subject is None:
        raise HTTPException(
            status_code=404,
            detail="Subject not found."
        )

    new_course = Course(
        name=data.name,
        subject_id=data.subject_id,
        description=data.description,
        price=data.price,
        status=data.status
    )

    db.add(new_course)
    db.commit()
    db.refresh(new_course)

    return {
        "message": "Курс успешно создан",
        "course_id": new_course.course_id
    }


@router.put("/{course_id}")
def update_course(
        data: CourseUpdate,
        course_id: int = Path(gt=0),
        user: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    course = db.scalar(
        select(Course).where(
            Course.course_id == course_id,
            Course.is_deleted == False
        )
    )

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    subject = db.scalar(
        select(Subject).where(
            Subject.subject_id == data.subject_id,
            Subject.is_deleted == False
        )
    )

    if subject is None:
        raise HTTPException(
            status_code=404,
            detail="Subject not found."
        )

    course.name = data.name
    course.subject_id = data.subject_id
    course.description = data.description
    course.price = data.price
    course.status = data.status

    db.commit()
    db.refresh(course)

    return {
        "message": "Курс успешно обновлён",
        "course_id": course.course_id
    }


@router.delete("/{course_id}")
def delete_course(
        course_id: int = Path(gt=0),
        user: User = Depends(check_admin_rights),
        db: Session = Depends(get_db)
):
    course = db.scalar(
        select(Course).where(
            Course.course_id == course_id,
            Course.is_deleted == False
        )
    )

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    course.is_deleted = True
    course.status = "archived"

    db.commit()

    return {
        "message": "Курс успешно удалён",
        "course_id": course_id
    }