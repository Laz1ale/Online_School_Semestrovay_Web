import pytest
from pydantic import ValidationError
from app.schemas import CourseCreating, UserRegister

def test_valid_course():
    course = CourseCreating(
        name="Математика ЕГЭ",
        description="Подготовка к экзамену",
        subject_id=1,
        price=5000,
        status="active"
    )

    assert course.price == 5000
    assert course.status == "active"



def test_negative_price():
    with pytest.raises(ValidationError):
        CourseCreating(
            name="Математика ЕГЭ",
            description="Подготовка к экзамену",
            subject_id=1,
            price=-500,
            status="active"
        )



def test_invalid_status():
    with pytest.raises(ValidationError):
        CourseCreating(
            name="Математика ЕГЭ",
            description="Подготовка к экзамену",
            subject_id=1,
            price=5000,
            status="unknown"
        )



def test_valid_registration():
    user = UserRegister(
        name="Иван Иванов",
        login="ivan123",
        password="password123",
        class_num=11
    )

    assert user.login == "ivan123"
    assert user.class_num == 11



def test_short_password():
    with pytest.raises(ValidationError):
        UserRegister(
            name="Иван Иванов",
            login="ivan123",
            password="1",
            class_num=11
        )



def test_invalid_class():
    with pytest.raises(ValidationError):
        UserRegister(
            name="Иван Иванов",
            login="ivan123",
            password="password123",
            class_num=12
        )
