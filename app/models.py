from datetime import datetime
from decimal import Decimal

from sqlalchemy import Integer, String, Boolean, SmallInteger
from sqlalchemy import ForeignKey, Numeric, Text, DateTime
from sqlalchemy import Identity, CheckConstraint, UniqueConstraint
from sqlalchemy import false, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

from sqlalchemy import Identity, false

class Subject(Base):
    __tablename__ = 'subjects'

    subject_id: Mapped[int] = mapped_column(Integer, Identity (always = True), primary_key = True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable = False, server_default = false())

class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    class_num: Mapped[int | None] = mapped_column("class", SmallInteger, nullable=True)
    login: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'student'"))
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())
    is_created: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("class between 1 and 11"),
        CheckConstraint("role in ('student', 'admin')"),
        CheckConstraint("role <> 'student' or class is not null"),
    )

class Course(Base):
    __tablename__ = "courses"

    course_id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    subject_id: Mapped[int] = mapped_column(Integer, ForeignKey("subjects.subject_id", ondelete="RESTRICT"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'draft'"))
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())
    is_created: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("price >= 0"),
        CheckConstraint("status in ('draft', 'active', 'archived')"),
    )

class Lesson(Base):
    __tablename__ = "lessons"

    lesson_id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    course_id: Mapped[int] = mapped_column(Integer, ForeignKey("courses.course_id", ondelete="RESTRICT"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    order_num: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())

    __table_args__ = (
        CheckConstraint("order_num > 0"),
        UniqueConstraint("course_id", "order_num"),
    )

UniqueConstraint("course_id", "order_num")


class Enrollment(Base):
    __tablename__ = "enrollments"

    enrollment_id: Mapped[int] = mapped_column(Integer, Identity(always=True), primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False)
    course_id: Mapped[int] = mapped_column(Integer, ForeignKey("courses.course_id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'active'"))
    enrolled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        CheckConstraint("status in ('active', 'completed', 'cancelled')"),
        UniqueConstraint("user_id", "course_id"),
    )

