from decimal import Decimal

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Subject, User, Course, Lesson, Enrollment
from app.security import hash_password


def seed():
    db = SessionLocal()

    try:
        subjects = [
            "Математика",
            "Русский язык",
            "Информатика",
            "Физика",
            "Обществознание"
        ]

        subject_ids = {}

        for name in subjects:
            subject = db.scalar(
                select(Subject).where(Subject.name == name)
            )

            if subject is None:
                subject = Subject(name=name)
                db.add(subject)
                db.flush()

            subject_ids[name] = subject.subject_id

        users = [
            {
                "name": "Администратор",
                "login": "admin",
                "password": "admin12345",
                "role": "admin",
                "class_num": None
            },
            {
                "name": "Александр Иванов",
                "login": "student1",
                "password": "student123",
                "role": "student",
                "class_num": 11
            },
            {
                "name": "Анна Петрова",
                "login": "student2",
                "password": "student123",
                "role": "student",
                "class_num": 9
            }
        ]

        user_ids = {}

        for data in users:
            user = db.scalar(
                select(User).where(User.login == data["login"])
            )

            if user is None:
                user = User(
                    name=data["name"],
                    login=data["login"],
                    password_hash=hash_password(data["password"]),
                    role=data["role"],
                    class_num=data["class_num"]
                )

                db.add(user)
                db.flush()

            user_ids[data["login"]] = user.user_id

        courses = [
            {
                "name": "Профильная математика ЕГЭ",
                "subject": "Математика",
                "description": "Подготовка к профильному ЕГЭ по математике.",
                "price": Decimal("5000.00")
            },
            {
                "name": "Математика ОГЭ",
                "subject": "Математика",
                "description": "Подготовка к экзамену по математике за 9 класс.",
                "price": Decimal("3500.00")
            },
            {
                "name": "Русский язык ЕГЭ",
                "subject": "Русский язык",
                "description": "Разбор тестовой части и написание сочинения.",
                "price": Decimal("4500.00")
            },
            {
                "name": "Информатика ЕГЭ",
                "subject": "Информатика",
                "description": "Алгоритмы, программирование и решение задач ЕГЭ.",
                "price": Decimal("5500.00")
            },
            {
                "name": "Физика ЕГЭ",
                "subject": "Физика",
                "description": "Механика, термодинамика и электродинамика.",
                "price": Decimal("4800.00")
            },
            {
                "name": "Обществознание ЕГЭ",
                "subject": "Обществознание",
                "description": "Подготовка по экономике, политике, праву и обществу.",
                "price": Decimal("4200.00")
            }
        ]

        course_ids = {}

        for data in courses:
            course = db.scalar(
                select(Course).where(
                    Course.name == data["name"],
                    Course.subject_id == subject_ids[data["subject"]]
                ).order_by(Course.course_id)
            )

            if course is None:
                course = Course(
                    name=data["name"],
                    subject_id=subject_ids[data["subject"]],
                    description=data["description"],
                    price=data["price"],
                    status="active"
                )

                db.add(course)
                db.flush()

            course_ids[data["name"]] = course.course_id

        lessons = [
            (
                "Профильная математика ЕГЭ",
                "Квадратные уравнения",
                "Решение квадратных уравнений через дискриминант.",
                1
            ),
            (
                "Профильная математика ЕГЭ",
                "Логарифмы",
                "Основные свойства логарифмов.",
                2
            ),
            (
                "Профильная математика ЕГЭ",
                "Производная",
                "Правила вычисления производной функции.",
                3
            ),
            (
                "Информатика ЕГЭ",
                "Системы счисления",
                "Перевод чисел между системами счисления.",
                1
            ),
            (
                "Информатика ЕГЭ",
                "Алгоритмы",
                "Основные алгоритмы сортировки и поиска.",
                2
            ),
            (
                "Информатика ЕГЭ",
                "Python",
                "Переменные, циклы, условия и функции.",
                3
            ),
            (
                "Математика ОГЭ",
                "Линейные уравнения",
                "Решение линейных уравнений с одной переменной.",
                1
            ),
            (
                "Русский язык ЕГЭ",
                "Орфография",
                "Основные правила правописания.",
                1
            ),
            (
                "Физика ЕГЭ",
                "Механика",
                "Основные законы Ньютона.",
                1
            ),
            (
                "Обществознание ЕГЭ",
                "Экономика",
                "Спрос, предложение и рыночное равновесие.",
                1
            )
        ]

        for course_name, name, content, order_num in lessons:
            course_id = course_ids[course_name]

            lesson = db.scalar(
                select(Lesson).where(
                    Lesson.course_id == course_id,
                    Lesson.order_num == order_num
                )
            )

            if lesson is None:
                lesson = Lesson(
                    course_id=course_id,
                    name=name,
                    content=content,
                    order_num=order_num
                )

                db.add(lesson)

        enrollments = [
            ("student1", "Профильная математика ЕГЭ"),
            ("student1", "Информатика ЕГЭ"),
            ("student2", "Математика ОГЭ")
        ]

        for login, course_name in enrollments:
            user_id = user_ids[login]
            course_id = course_ids[course_name]

            enrollment = db.scalar(
                select(Enrollment).where(
                    Enrollment.user_id == user_id,
                    Enrollment.course_id == course_id
                )
            )

            if enrollment is None:
                enrollment = Enrollment(
                    user_id=user_id,
                    course_id=course_id,
                    status="active"
                )

                db.add(enrollment)

        db.commit()

        print("База данных успешно наполнена.")

    except Exception as error:
        db.rollback()
        print(f"Ошибка наполнения базы: {error}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed()