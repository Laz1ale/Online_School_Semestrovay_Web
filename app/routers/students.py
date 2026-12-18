from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database import get_db
from app.models import User, Course, Enrollment, Lesson
from app.schemas import EnrollmentCreate
from app.dependencies import require_student

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("/enroll")
def enroll_course(
        data: EnrollmentCreate,
        user: User = Depends(require_student),
        db: Session = Depends(get_db)
):
    course = db.scalar(
        select(Course).where(
            Course.course_id == data.course_id,
            Course.is_deleted == False,
            Course.status == "active"
        )
    )

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found."
        )

    existing_enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == user.user_id,
            Enrollment.course_id == data.course_id
        )
    )

    if existing_enrollment is not None:
        if existing_enrollment.status == "cancelled":
            existing_enrollment.status = "active"
            db.commit()

            return {
                "message": "Запись на курс восстановлена",
                "enrollment_id": existing_enrollment.enrollment_id
            }

        raise HTTPException(
            status_code=409,
            detail="You are already enrolled in this course."
        )

    new_enrollment = Enrollment(
        user_id=user.user_id,
        course_id=data.course_id,
        status="active"
    )

    db.add(new_enrollment)
    db.commit()
    db.refresh(new_enrollment)

    return {
        "message": "Вы успешно записались на курс",
        "enrollment_id": new_enrollment.enrollment_id
    }


@router.get("/my-courses")
def get_my_courses(
        user: User = Depends(require_student),
        db: Session = Depends(get_db)
):
    courses = db.execute(
        select(Course, Enrollment)
        .join(
            Enrollment,
            Course.course_id == Enrollment.course_id
        )
        .where(
            Enrollment.user_id == user.user_id,
            Enrollment.status.in_(["active", "completed"]),
            Course.is_deleted == False
        )
    ).all()

    return [
        {
            "enrollment_id": enrollment.enrollment_id,
            "course_id": course.course_id,
            "name": course.name,
            "description": course.description,
            "price": course.price,
            "status": enrollment.status,
            "enrolled_at": enrollment.enrolled_at
        }
        for course, enrollment in courses
    ]


@router.post("/enrollments/{enrollment_id}/cancel")
def cancel_enrollment(
        enrollment_id: int = Path(gt=0),
        user: User = Depends(require_student),
        db: Session = Depends(get_db)
):
    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.enrollment_id == enrollment_id,
            Enrollment.user_id == user.user_id
        )
    )

    if enrollment is None:
        raise HTTPException(
            status_code=404,
            detail="Enrollment not found."
        )

    if enrollment.status != "active":
        raise HTTPException(
            status_code=409,
            detail="Only active enrollment can be cancelled."
        )

    enrollment.status = "cancelled"

    db.commit()

    return {
        "message": "Запись на курс отменена"
    }


@router.get("/courses/{course_id}/lessons")
def get_course_lessons(
        course_id: int = Path(gt=0),
        user: User = Depends(require_student),
        db: Session = Depends(get_db)
):
    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == user.user_id,
            Enrollment.course_id == course_id,
            Enrollment.status.in_(["active", "completed"])
        )
    )

    if enrollment is None:
        raise HTTPException(
            status_code=403,
            detail="You are not enrolled in this course."
        )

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

    lessons = db.scalars(
        select(Lesson).where(
            Lesson.course_id == course_id,
            Lesson.is_deleted == False
        ).order_by(Lesson.order_num)
    ).all()

    return lessons


@router.get("/lessons/{lesson_id}")
def get_lesson(
        lesson_id: int = Path(gt=0),
        user: User = Depends(require_student),
        db: Session = Depends(get_db)
):
    lesson = db.scalar(
        select(Lesson)
        .join(Course, Lesson.course_id == Course.course_id)
        .where(
            Lesson.lesson_id == lesson_id,
            Lesson.is_deleted == False,
            Course.is_deleted == False
        )
    )

    if lesson is None:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found."
        )

    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == user.user_id,
            Enrollment.course_id == lesson.course_id,
            Enrollment.status.in_(["active", "completed"])
        )
    )

    if enrollment is None:
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this lesson."
        )

    return lesson