"""Наповнення бази демонстраційними даними.

Запуск:  python seed.py          (пересоздає БД)
Дані проходять через ті самі патерни, що й робочі запити:
UserFactory, CourseDirector/CourseBuilder, LearningFacade, EventBus.
"""
import random
from datetime import datetime, timedelta

from sqlalchemy import select

from app.core.database import Database
from app.models import (Category, Certificate, Enrollment, Notification, Payment, PromoCode,
                        Review, TestAttempt, User)
from app.patterns.builder import CourseDirector
from app.patterns.factories import UserFactory
from app.patterns.observer import register_default_observers
from app.services.learning_facade import LearningFacade

random.seed(12)
VIDEO = "/media/lecture.mp4"

CATEGORIES = [
    ("Програмування", "programming", "Мови програмування, веб-розробка, архітектура ПЗ"),
    ("Маркетинг", "marketing", "Digital-маркетинг, SMM, аналітика кампаній"),
    ("Дизайн", "design", "UI/UX, графічний дизайн, прототипування"),
    ("Дані та аналітика", "data", "SQL, аналіз даних, машинне навчання"),
]

TEACHERS = [
    ("koval@edu.ua", "Андрій Коваль", "Senior Python-розробник, 10 років у backend-розробці."),
    ("shevchuk@edu.ua", "Марія Шевчук", "Head of Marketing, викладає digital-маркетинг з 2018 року."),
    ("boyko@edu.ua", "Ірина Бойко", "Продуктова дизайнерка, ментор UX-спільноти Львова."),
    ("melnyk@edu.ua", "Олег Мельник", "Data analyst, кандидат технічних наук."),
]

STUDENTS = [
    ("student@edu.ua", "Денис Карпенко"), ("lysenko@edu.ua", "Софія Лисенко"),
    ("hnatiuk@edu.ua", "Максим Гнатюк"), ("tkachuk@edu.ua", "Анна Ткачук"),
    ("romaniuk@edu.ua", "Богдан Романюк"), ("savchuk@edu.ua", "Вікторія Савчук"),
    ("petrenko@edu.ua", "Тарас Петренко"), ("kravets@edu.ua", "Юлія Кравець"),
    ("oliinyk@edu.ua", "Назар Олійник"), ("moroz@edu.ua", "Христина Мороз"),
    ("bondar@edu.ua", "Ігор Бондар"), ("zaiets@edu.ua", "Олена Заєць"),
]


def single(text, options, correct, points=1):
    return {"text": text, "qtype": "single", "points": points,
            "options": [{"text": o, "is_correct": i == correct} for i, o in enumerate(options)]}


def multiple(text, options, correct, points=2):
    return {"text": text, "qtype": "multiple", "points": points,
            "options": [{"text": o, "is_correct": i in correct} for i, o in enumerate(options)]}


def text_q(text, answer, points=2):
    return {"text": text, "qtype": "text", "points": points, "correct_text": answer}


def module(title, video, reading, questions, reading_text=None, preview=False):
    reading_text = reading_text or (
        f"## {reading}\n\nУ цьому матеріалі розглянуто ключові поняття теми «{title}». "
        "Прочитайте конспект, виконайте приклади самостійно та переходьте до тесту модуля.\n\n"
        "**Основні тези:**\n- поняття та терміни;\n- типові задачі й підходи до їх розв'язання;\n"
        "- практичні поради та поширені помилки.\n"
    )
    return {"title": title, "lessons": [
        {"kind": "video", "title": video, "video_url": VIDEO, "duration_min": random.choice([12, 15, 18, 20]),
         "content": "Відеолекція модуля. Конспект — у наступному уроці.", "is_preview": preview},
        {"kind": "text", "title": reading, "content": reading_text},
        {"kind": "quiz", "title": f"Тест: {title}", "questions": questions},
    ]}


def build_specs(cat):
    return [
        {"teacher": 0, "category_id": cat["programming"], "level": "beginner", "price": 0, "publish": True,
         "title": "Python для початківців",
         "short_description": "Синтаксис, типи даних, функції та перші програми на Python.",
         "description": "Курс для тих, хто починає програмувати з нуля. Ви встановите Python, навчитеся працювати зі змінними, умовами, циклами, функціями та колекціями, а наприкінці напишете власний консольний застосунок.",
         "modules": [
             module("Знайомство з Python", "Встановлення та перша програма", "Змінні й типи даних", [
                 single("Яка функція виводить текст у консоль?", ["echo()", "print()", "write()", "console.log()"], 1),
                 single("Який тип має значення 3.14?", ["int", "str", "float", "bool"], 2),
                 text_q("Як називається функція, що повертає довжину списку?", "len"),
             ], preview=True, reading_text=(
                 "## Змінні й типи даних\n\nУ Python змінна створюється в момент присвоєння: `age = 20`. "
                 "Тип визначається автоматично (динамічна типізація).\n\n"
                 "**Основні вбудовані типи:**\n- `int` — цілі числа;\n- `float` — дійсні числа;\n"
                 "- `str` — рядки;\n- `bool` — логічні значення `True`/`False`.\n\n"
                 "Функція `type(x)` повертає тип значення, а `len(x)` — довжину рядка чи колекції.")),
             module("Керування потоком", "Умови та цикли", "Конспект: if, for, while", [
                 single("Який оператор перериває цикл?", ["continue", "pass", "break", "return"], 2),
                 multiple("Які з конструкцій є циклами в Python?", ["for", "while", "repeat", "foreach"], [0, 1]),
                 single("Що поверне range(3)?", ["0, 1, 2", "1, 2, 3", "0, 1, 2, 3", "3"], 0),
             ]),
             module("Функції та колекції", "Функції, списки, словники", "Конспект: def, list, dict", [
                 single("Яке ключове слово оголошує функцію?", ["func", "def", "function", "lambda"], 1),
                 multiple("Які типи є змінюваними (mutable)?", ["list", "tuple", "dict", "str"], [0, 2]),
                 text_q("Яким методом додають елемент у кінець списку?", "append"),
             ]),
         ]},
        {"teacher": 0, "category_id": cat["programming"], "level": "intermediate", "price": 1200, "publish": True,
         "title": "Веб-розробка з FastAPI",
         "short_description": "REST API, валідація даних, SQLAlchemy та автентифікація JWT.",
         "description": "Практичний курс зі створення сучасних REST API на FastAPI: маршрути, Pydantic-схеми, робота з БД через SQLAlchemy 2.0, автентифікація, тестування та розгортання.",
         "modules": [
             module("Основи REST", "Що таке REST API", "HTTP-методи та коди відповідей", [
                 single("Який HTTP-метод використовують для створення ресурсу?", ["GET", "POST", "DELETE", "HEAD"], 1),
                 single("Що означає код 404?", ["Успіх", "Не знайдено", "Помилка сервера", "Немає прав"], 1),
                 multiple("Які методи є ідемпотентними?", ["GET", "PUT", "POST", "DELETE"], [0, 1, 3]),
             ], preview=True),
             module("FastAPI на практиці", "Маршрути та Pydantic", "Dependency Injection у FastAPI", [
                 single("Яка бібліотека відповідає за валідацію в FastAPI?", ["Marshmallow", "Pydantic", "Cerberus", "attrs"], 1),
                 single("Як у FastAPI оголошують залежність?", ["Inject()", "Depends()", "Provide()", "@inject"], 1),
                 text_q("Як називається вбудована інтерактивна документація FastAPI (за адресою /docs)?", "swagger"),
             ]),
             module("База даних і безпека", "SQLAlchemy 2.0", "JWT-автентифікація", [
                 single("Що зберігається в payload JWT?", ["Пароль", "Claims (твердження)", "Приватний ключ", "Сесія БД"], 1),
                 multiple("Що належить до ORM SQLAlchemy?", ["Session", "DeclarativeBase", "Router", "mapped_column"], [0, 1, 3]),
                 single("Як зберігати паролі?", ["Відкритим текстом", "Base64", "Хеш із сіллю", "У JWT"], 2),
             ]),
         ]},
        {"teacher": 0, "category_id": cat["programming"], "level": "advanced", "price": 1500, "publish": True,
         "title": "Шаблони проєктування GoF на практиці",
         "short_description": "23 класичні патерни, SOLID і GRASP на прикладах реальних систем.",
         "description": "Розбираємо породжувальні, структурні та поведінкові патерни «Банди чотирьох», принципи SOLID і GRASP. Кожен патерн — з прикладом коду та задачею для самостійної роботи.",
         "modules": [
             module("Породжувальні патерни", "Singleton, Factory Method, Builder", "Коли який породжувальний патерн обирати", [
                 single("Який патерн гарантує єдиний екземпляр класу?", ["Factory", "Singleton", "Prototype", "Builder"], 1),
                 single("Який патерн будує складний об'єкт покроково?", ["Builder", "Adapter", "Observer", "Proxy"], 0),
                 text_q("Як називається патерн, що делегує створення об'єкта підкласам?", "factory method"),
             ], preview=True),
             module("Структурні патерни", "Composite, Facade, Proxy, Decorator", "Структурні патерни: конспект", [
                 single("Який патерн надає спрощений інтерфейс до підсистеми?", ["Facade", "Bridge", "Flyweight", "Command"], 0),
                 multiple("Які патерни є структурними?", ["Composite", "Proxy", "Strategy", "Decorator"], [0, 1, 3]),
                 single("Деревоподібні структури «частина-ціле» описує патерн…", ["Composite", "Iterator", "Visitor", "State"], 0),
             ]),
             module("Поведінкові патерни", "Strategy, Observer, State, Template Method", "Поведінкові патерни: конспект", [
                 single("Який патерн дозволяє підміняти алгоритм під час виконання?", ["Strategy", "Singleton", "Memento", "Facade"], 0),
                 single("Підписка на події — це патерн…", ["Observer", "Mediator", "Builder", "Adapter"], 0),
                 text_q("Який патерн змінює поведінку об'єкта залежно від його внутрішнього стану?", "state"),
             ]),
         ]},
        {"teacher": 0, "category_id": cat["programming"], "level": "intermediate", "price": 1100, "publish": True,
         "title": "React: сучасний фронтенд",
         "short_description": "Компоненти, хуки, маршрутизація та робота з REST API.",
         "description": "Від JSX до повноцінного SPA: стан і хуки, React Router, взаємодія з бекендом, оптимізація рендерингу.",
         "modules": [
             module("Компоненти та JSX", "Перший компонент", "Props і state", [
                 single("Який хук зберігає локальний стан?", ["useEffect", "useState", "useMemo", "useRef"], 1),
                 single("Що таке props?", ["Глобальний стан", "Вхідні параметри компонента", "CSS-класи", "Маршрути"], 1),
                 multiple("Що з цього — хуки React?", ["useEffect", "useContext", "useFetch", "useReducer"], [0, 1, 3]),
             ], preview=True),
             module("SPA та API", "React Router", "Запити до REST API", [
                 single("Який хук викликає побічні ефекти?", ["useEffect", "useState", "useId", "useMemo"], 0),
                 text_q("Яка вбудована функція браузера виконує HTTP-запити?", "fetch"),
                 single("Що повертає fetch()?", ["Рядок", "Promise", "JSON", "XMLHttpRequest"], 1),
             ]),
         ]},
        {"teacher": 1, "category_id": cat["marketing"], "level": "beginner", "price": 800, "publish": True,
         "title": "Основи digital-маркетингу",
         "short_description": "Воронка продажів, канали просування та базова аналітика.",
         "description": "Курс дає цілісне уявлення про digital-маркетинг: від позиціонування й цільової аудиторії до вибору каналів і вимірювання результатів.",
         "modules": [
             module("Маркетингова стратегія", "Цільова аудиторія та позиціонування", "Воронка AIDA", [
                 single("Що означає перша літера в AIDA?", ["Action", "Attention", "Audience", "Analytics"], 1),
                 multiple("Що належить до digital-каналів?", ["SEO", "Email", "Білборд", "SMM"], [0, 1, 3]),
                 single("CTR — це…", ["Вартість ліда", "Клікабельність", "Конверсія", "Охоплення"], 1),
             ], preview=True),
             module("Аналітика", "Метрики ефективності", "Google Analytics: основи", [
                 single("ROI показує…", ["Охоплення", "Окупність інвестицій", "Кількість лідів", "Частку ринку"], 1),
                 text_q("Як англійською скорочено називають вартість залучення клієнта?", "cac"),
                 single("Конверсія — це відношення…", ["Цільових дій до відвідувачів", "Кліків до показів", "Витрат до доходу", "Лайків до підписників"], 0),
             ]),
         ]},
        {"teacher": 1, "category_id": cat["marketing"], "level": "intermediate", "price": 950, "publish": True,
         "title": "SMM та контент-стратегія",
         "short_description": "Контент-план, таргетована реклама та робота зі спільнотою.",
         "description": "Як будувати присутність бренду в соцмережах: стратегія, контент-план, формати, таргетинг і аналіз результатів.",
         "modules": [
             module("Контент-стратегія", "Tone of voice бренду", "Контент-план на місяць", [
                 single("Що таке tone of voice?", ["Логотип", "Стиль комунікації бренду", "Бюджет", "Таргетинг"], 1),
                 multiple("Які формати підходять для Instagram?", ["Reels", "Stories", "Подкаст", "Карусель"], [0, 1, 3]),
                 single("ER — це показник…", ["Залученості", "Доходу", "Охоплення", "Витрат"], 0),
             ], preview=True),
             module("Таргетована реклама", "Налаштування кампаній", "A/B-тестування креативів", [
                 single("A/B-тест порівнює…", ["Два варіанти креативу", "Дві соцмережі", "Два бюджети", "Дві аудиторії одночасно"], 0),
                 text_q("Як називають схожу аудиторію, яку будує рекламний кабінет (англ.)?", "lookalike"),
                 single("CPM — це ціна за…", ["Клік", "1000 показів", "Ліда", "Продаж"], 1),
             ]),
         ]},
        {"teacher": 2, "category_id": cat["design"], "level": "beginner", "price": 1000, "publish": True,
         "title": "UI/UX дизайн у Figma",
         "short_description": "Дослідження користувачів, вайрфрейми та інтерактивні прототипи.",
         "description": "Повний цикл створення інтерфейсу: дослідження, user flow, вайрфрейми, дизайн-система та прототип у Figma.",
         "modules": [
             module("UX-дослідження", "Хто такі користувачі", "Персони та user flow", [
                 single("Персона — це…", ["Реальний клієнт", "Узагальнений портрет користувача", "Тип шрифту", "Макет"], 1),
                 multiple("Що належить до методів UX-дослідження?", ["Інтерв'ю", "Юзабіліті-тест", "Кернінг", "Опитування"], [0, 1, 3]),
                 single("Вайрфрейм — це…", ["Фінальний дизайн", "Схематичний макет", "Логотип", "Анімація"], 1),
             ], preview=True),
             module("Робота у Figma", "Компоненти та Auto Layout", "Дизайн-система", [
                 single("Auto Layout у Figma потрібен для…", ["Анімацій", "Адаптивного розміщення елементів", "Експорту", "Коментарів"], 1),
                 text_q("Як у Figma називається елемент, що перевикористовується (англ.)?", "component"),
                 single("Сітка в дизайні потрібна для…", ["Вирівнювання", "Кольору", "Шрифтів", "Іконок"], 0),
             ]),
         ]},
        {"teacher": 2, "category_id": cat["design"], "level": "intermediate", "price": 900, "publish": True,
         "title": "Графічний дизайн: композиція і колір",
         "short_description": "Теорія кольору, типографіка та композиція для цифрових медіа.",
         "description": "Розбираємо базові закони композиції, кольорові моделі, контраст і типографіку на прикладах реальних проєктів.",
         "modules": [
             module("Колір", "Кольорові моделі", "Колірне коло та гармонії", [
                 single("Яка модель використовується для екранів?", ["CMYK", "RGB", "Pantone", "LAB"], 1),
                 multiple("Які гармонії існують?", ["Комплементарна", "Тріада", "Лінійна", "Аналогова"], [0, 1, 3]),
                 single("Контраст впливає на…", ["Читабельність", "Розмір файлу", "Формат", "Роздільність"], 0),
             ], preview=True),
             module("Типографіка", "Шрифтові пари", "Ієрархія тексту", [
                 single("Кернінг — це…", ["Інтерліньяж", "Відстань між парою символів", "Розмір шрифту", "Накреслення"], 1),
                 text_q("Як називається міжрядковий інтервал?", "інтерліньяж"),
                 single("Шрифти з засічками англійською називають…", ["Sans", "Serif", "Mono", "Script"], 1),
             ]),
         ]},
        {"teacher": 3, "category_id": cat["data"], "level": "beginner", "price": 700, "publish": True,
         "title": "SQL та аналіз даних",
         "short_description": "SELECT, JOIN, агрегатні функції та аналітичні запити.",
         "description": "Навчитеся отримувати відповіді на бізнес-питання за допомогою SQL: вибірки, з'єднання таблиць, групування та віконні функції.",
         "modules": [
             module("Основи SQL", "Реляційні бази даних", "SELECT і WHERE", [
                 single("Який оператор вибирає дані?", ["INSERT", "SELECT", "UPDATE", "CREATE"], 1),
                 single("Що повертає COUNT(*)?", ["Суму", "Кількість рядків", "Середнє", "Максимум"], 1),
                 text_q("Яке ключове слово сортує результат?", "order by"),
             ], preview=True),
             module("З'єднання та агрегати", "JOIN-и", "GROUP BY і HAVING", [
                 multiple("Які види JOIN існують?", ["INNER", "LEFT", "MIDDLE", "FULL"], [0, 1, 3]),
                 single("HAVING фільтрує…", ["Рядки до групування", "Групи після агрегування", "Стовпці", "Таблиці"], 1),
                 single("Первинний ключ має бути…", ["Унікальним", "Текстовим", "Порожнім", "Дробовим"], 0),
             ]),
         ]},
        {"teacher": 3, "category_id": cat["data"], "level": "advanced", "price": 1600, "publish": False,
         "title": "Машинне навчання: вступ",
         "short_description": "Регресія, класифікація та оцінювання моделей (у розробці).",
         "description": "Курс готується до публікації.",
         "modules": [
             module("Основи ML", "Що таке машинне навчання", "Навчання з учителем", [
                 single("Регресія прогнозує…", ["Категорію", "Числове значення", "Кластер", "Правило"], 1),
                 single("Перенавчання — це…", ["Underfitting", "Overfitting", "Regularization", "Bagging"], 1),
             ]),
         ]},
    ]


def answer_for(question, skill: float):
    """Імітує відповідь студента з певним рівнем підготовки."""
    if question.qtype == "text":
        r = random.random()
        if r < skill:
            return question.correct_text
        return random.choice(["не впевнений", "щось схоже", (question.correct_text or "")[:3]])
    correct = [o.id for o in question.options if o.is_correct]
    wrong = [o.id for o in question.options if not o.is_correct]
    if question.qtype == "single":
        return correct[0] if random.random() < skill else random.choice(wrong)
    return correct if random.random() < skill else correct[:1] + wrong[:1]


def run():
    db_ = Database()
    db_.drop_all()
    db_.create_all()
    register_default_observers()
    db = db_.session()

    admin = UserFactory.create("admin", email="admin@edu.ua", full_name="Адміністратор платформи", password="admin123")
    db.add(admin)
    cats = {}
    for name, slug, desc in CATEGORIES:
        c = Category(name=name, slug=slug, description=desc)
        db.add(c)
        db.flush()
        cats[slug] = c.id
    teachers = []
    for email, name, bio in TEACHERS:
        t = UserFactory.create("teacher", email=email, full_name=name, password="teacher123", bio=bio)
        db.add(t)
        teachers.append(t)
    students = []
    for email, name in STUDENTS:
        s = UserFactory.create("student", email=email, full_name=name, password="student123")
        db.add(s)
        students.append(s)
    db.flush()

    director = CourseDirector()
    courses = []
    for spec in build_specs(cats):
        course = director.construct(spec, teachers[spec["teacher"]].id)
        db.add(course)
        courses.append(course)
    db.flush()

    db.add_all([
        PromoCode(code="WINTER2026", discount_percent=20, max_uses=100),
        PromoCode(code="STUDENT15", discount_percent=15),
        PromoCode(code="SUMMER25", discount_percent=25, valid_until=datetime(2026, 8, 31), is_active=False),
    ])
    db.commit()

    facade = LearningFacade(db)
    published = [c for c in courses if c.status == "published"]
    year_start = datetime(2026, 1, 10)

    def simulate(student, course, completion: float, skill: float, when: datetime, promo=None):
        enrollment = facade.enroll(student, course.id, promo)
        lessons = [l for m in course.modules for l in m.lessons]
        to_do = lessons[: max(0, round(len(lessons) * completion))]
        for lesson in to_do:
            if lesson.kind == "quiz":
                answers = {str(q.id): answer_for(q, skill) for q in lesson.questions}
                res = facade.submit_quiz(student, lesson.id, answers)
                if not res["passed"] and res["status"] == "graded" and random.random() < 0.8:
                    answers = {str(q.id): answer_for(q, 0.95) for q in lesson.questions}
                    facade.submit_quiz(student, lesson.id, answers)
                elif res["status"] == "pending_review":
                    break  # чекає перевірки викладача
            else:
                facade.complete_lesson(student, lesson.id)
        # Розносимо дати подій по року, щоб звіти були показовими
        enrollment.enrolled_at = when
        for p in db.scalars(select(Payment).where(Payment.user_id == student.id, Payment.course_id == course.id)):
            p.created_at = when
        for i, a in enumerate(db.scalars(select(TestAttempt).where(TestAttempt.user_id == student.id))):
            if a.lesson.module.course_id == course.id:
                a.created_at = when + timedelta(days=3 + 2 * i)
        if enrollment.completed_at:
            enrollment.completed_at = when + timedelta(days=random.randint(14, 40))
            if enrollment.certificate:
                enrollment.certificate.issued_at = enrollment.completed_at
        db.commit()
        return enrollment

    demo = students[0]
    by_title = {c.title: c for c in courses}
    simulate(demo, by_title["Python для початківців"], 1.0, 1.0, datetime(2026, 9, 5))
    simulate(demo, by_title["SQL та аналіз даних"], 1.0, 1.0, datetime(2026, 10, 2))
    simulate(demo, by_title["Веб-розробка з FastAPI"], 0.45, 1.0, datetime(2026, 11, 12), promo="STUDENT15")
    simulate(demo, by_title["Шаблони проєктування GoF на практиці"], 0.0, 1.0, datetime(2026, 12, 1))

    weights = [9, 7, 5, 6, 6, 4, 5, 3, 7]
    for s in students[1:]:
        k = random.randint(2, 5)
        chosen = set()
        while len(chosen) < k:
            chosen.add(random.choices(range(len(published)), weights=weights)[0])
        for idx in chosen:
            course = published[idx]
            when = year_start + timedelta(days=random.randint(0, 330))
            completion = random.choice([0.2, 0.5, 0.8, 1.0, 1.0, 1.0])
            promo = random.choice([None, None, None, "WINTER2026", "STUDENT15"])
            e = simulate(s, course, completion, random.uniform(0.55, 0.95), when, promo)
            if random.random() < 0.75:
                rating = random.choices([5, 4, 3], weights=[6, 3, 1])[0]
                comment = random.choice([
                    "Чудовий курс, усе зрозуміло пояснено!", "Багато практики, рекомендую.",
                    "Корисно, але хотілося б більше прикладів.", "Викладач пояснює дуже доступно.",
                    "Добра структура та цікаві тести.", ""])
                facade.add_review(s, course.id, rating, comment)
                db.scalar(select(Review).where(Review.user_id == s.id, Review.course_id == course.id)).created_at = when + timedelta(days=20)
            _ = e
    db.commit()

    # Демо-відгук і прочитані старі сповіщення
    facade.add_review(demo, by_title["Python для початківців"].id, 5, "Ідеальний старт у програмуванні!")
    for n in db.scalars(select(Notification)):
        n.is_read = random.random() < 0.6 if n.user_id != demo.id else n.kind not in ("certificate", "enrollment")
    db.commit()

    print("База даних заповнена:")
    for model in (User, Enrollment, Payment, TestAttempt, Certificate, Review, Notification):
        print(f"  {model.__tablename__:16} {len(db.scalars(select(model)).all())}")
    print("\nОблікові записи: admin@edu.ua/admin123, koval@edu.ua/teacher123, student@edu.ua/student123")
    db.close()


if __name__ == "__main__":
    run()
