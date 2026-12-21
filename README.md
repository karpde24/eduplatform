# EduPlatform — система онлайн-освіти

Курсова робота з дисципліни «Документування програмного забезпечення та шаблони проєктування»
(НУ «Львівська політехніка»), **варіант 12 — Система онлайн-освіти (курси)**.

Вебзастосунок, у якому студенти переглядають каталог курсів, записуються на навчання, дивляться
відеолекції, складають тести після модулів і отримують сертифікати; викладачі створюють курси та
перевіряють тести; адміністратор керує користувачами, категоріями, промокодами й формує звіти.

![Головна сторінка](docs/screenshots/home.jpg)

## Можливості

| Роль | Функції |
|---|---|
| Гість | каталог курсів, фільтри (категорія, рівень, викладач, ціна), пошук, попередній перегляд програми, перевірка сертифіката за номером |
| Студент | запис на курс з оплатою (імітація) і промокодами, відеолекції та матеріали, онлайн-тести, прогрес, історія навчання, сертифікати, рекомендовані курси, відгуки, сповіщення |
| Викладач | створення та редагування курсів (модулі, уроки, питання), публікація, перевірка відкритих відповідей, статистика успішності студентів |
| Адміністратор | користувачі й ролі, категорії, промокоди, модерація курсів, звіти: популярність курсів, рейтинг викладачів, фінансові показники |

## Технологічний стек

* **Бекенд:** Python 3.11+, FastAPI (REST API), SQLAlchemy 2.0 (ORM), Pydantic v2, JWT (PyJWT), SQLite (або PostgreSQL через `DATABASE_URL`), pytest.
* **Фронтенд:** React 18, Vite, React Router, Recharts, React Icons.

## Шаблони проєктування (GoF)

| Патерн | Де застосовано | Файл |
|---|---|---|
| Singleton | `Settings`, `Database`, `EventBus` (через метаклас `SingletonMeta`) | `backend/app/patterns/singleton.py` |
| Factory Method | `UserFactory` (ролі користувачів), `LessonFactory` (відео / текст / тест) | `backend/app/patterns/factories.py` |
| Builder | `CourseBuilder` + `CourseDirector` — покрокове створення курсу | `backend/app/patterns/builder.py` |
| Composite | дерево Курс → Модуль → Урок для тривалості й прогресу | `backend/app/patterns/composite.py` |
| Strategy | ціноутворення, оцінювання питань, рекомендації курсів | `pricing.py`, `grading.py`, `recommendation.py` |
| Observer | `EventBus` + `NotificationObserver`, `AuditLogObserver` | `backend/app/patterns/observer.py` |
| State | життєвий цикл запису на курс (Active / Completed / Cancelled) | `backend/app/patterns/state.py` |
| Template Method | звіти `ReportTemplate.generate()` | `backend/app/patterns/reports.py` |
| Proxy | `LessonAccessProxy` — захищений доступ до матеріалів уроку | `backend/app/patterns/proxy.py` |
| Facade | `LearningFacade` — єдина точка входу до навчального процесу | `backend/app/services/learning_facade.py` |

Діаграми (Use Case, класів, ER, архітектура, послідовності, станів) — у [`docs/diagrams`](docs/diagrams).

## Структура проєкту

```
eduplatform/
├── backend/
│   ├── app/
│   │   ├── api/routers/      # REST-контролери: auth, catalog, learning, student, teacher, admin
│   │   ├── core/             # конфігурація, БД, безпека (JWT), винятки
│   │   ├── models/           # ORM-моделі SQLAlchemy
│   │   ├── patterns/         # реалізації GoF-патернів
│   │   ├── repositories/     # репозиторії доступу до даних
│   │   ├── schemas/          # Pydantic-схеми запитів
│   │   ├── services/         # LearningFacade, TeacherService, серіалізатори
│   │   └── main.py           # точка входу FastAPI
│   ├── media/lecture.mp4     # демонстраційна відеолекція
│   ├── tests/                # модульні та інтеграційні тести (pytest)
│   ├── seed.py               # наповнення БД демо-даними
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # Header, CourseCard, UI-компоненти
│   │   ├── pages/            # каталог, курс, навчання, кабінети, адмін-панель
│   │   ├── api.js, auth.jsx, hooks.js
│   │   └── styles.css
│   └── package.json
└── docs/                     # діаграми та скріншоти
```

## Запуск локально

Потрібні **Python 3.11+** і **Node.js 18+**.

### 1. Бекенд

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate
pip install -r requirements.txt
python seed.py                      # створює БД eduplatform.db з демо-даними
uvicorn app.main:app --reload       # http://localhost:8000
```

Інтерактивна документація API (Swagger UI): <http://localhost:8000/docs>.

### 2. Фронтенд (режим розробки)

```bash
cd frontend
npm install
npm run dev                         # http://localhost:5173
```

Vite проксіює запити `/api` і `/media` на `http://localhost:8000`.

### Варіант «один сервер»

```bash
cd frontend && npm install && npm run build
cd ../backend && uvicorn app.main:app
```

Після збирання FastAPI сам віддає фронтенд із `frontend/dist`, тож усе працює на <http://localhost:8000>.

### Демо-облікові записи (після `python seed.py`)

| Роль | Email | Пароль |
|---|---|---|
| Студент | student@edu.ua | student123 |
| Викладач | koval@edu.ua | teacher123 |
| Адміністратор | admin@edu.ua | admin123 |

Промокоди: `WINTER2026` (−20 %), `STUDENT15` (−15 %).

## Тести

```bash
cd backend
pytest -q
```

## Змінні оточення

| Змінна | Призначення | За замовчуванням |
|---|---|---|
| `DATABASE_URL` | рядок підключення SQLAlchemy | `sqlite:///backend/eduplatform.db` |
| `SECRET_KEY` | ключ підпису JWT | dev-ключ (змініть у продакшені) |
| `TOKEN_TTL_MINUTES` | час життя токена | 720 |
| `CORS_ORIGINS` | дозволені origin-и фронтенду | `http://localhost:5173` |
| `QUIZ_PASS_THRESHOLD` | прохідна частка балів тесту | 0.6 |

## Скріншоти

| | |
|---|---|
| ![Курс](docs/screenshots/course.jpg) | ![Навчання](docs/screenshots/learning.jpg) |
| ![Кабінет студента](docs/screenshots/student-dashboard.jpg) | ![Кабінет викладача](docs/screenshots/teacher-dashboard.jpg) |

![Звіти адміністратора](docs/screenshots/admin-reports.jpg)

---
Автор: Денис Карпенко, група ІР-44.
