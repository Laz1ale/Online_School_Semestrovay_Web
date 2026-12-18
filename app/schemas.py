from pydantic import BaseModel, Field
from decimal import Decimal
from typing import Literal

class UserRegister(BaseModel):
    name : str = Field(min_length = 3, max_length = 100)
    class_num : int = Field(ge = 1, le = 11)
    login : str = Field(min_length = 4, max_length = 30)
    password : str = Field(min_length = 8, max_length = 128)

class UserLogin(BaseModel):
    login: str = Field(min_length=4, max_length=30)
    password: str = Field(min_length=8, max_length=128)

class CourseCreating(BaseModel):
    name : str = Field(min_length  = 3, max_length = 100)
    subject_id : int = Field(gt = 0)
    description: str = Field(min_length=1)
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    status: Literal["draft", "active", "archived"] = "draft"

class CourseUpdate(CourseCreating):
    pass

class EnrollmentCreate(BaseModel):
    course_id: int = Field(gt=0)