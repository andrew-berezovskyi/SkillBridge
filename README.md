# SkillBridge — community workshops platform

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-0C4B33?logo=django&logoColor=white)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white)
![HTMX](https://img.shields.io/badge/HTMX-2.0-3366CC)
![CI](https://github.com/andrew-berezovskyi/Django-project/actions/workflows/ci.yml/badge.svg)

> Українська версія нижче. [English version](#english-version)

SkillBridge — навчальний, але повністю працездатний Django-проєкт для пошуку та організації невеликих тематичних зустрічей. Людина може знайти воркшоп, відфільтрувати події за темою та форматом, забронювати місце, а після реєстрації — створювати й адмініструвати власні зустрічі.

Проєкт свідомо зроблено як класичний server-rendered застосунок: Django відповідає за бізнес-логіку, HTML генерується шаблонами, Bootstrap 5 забезпечує адаптивну сітку, HTMX точково оновлює каталог і кнопку реєстрації без повного перезавантаження, а Alpine.js керує невеликими станами інтерфейсу. Це дає швидкий інтерфейс без складності окремого SPA та REST API.

## Яку проблему вирішує проєкт

Люди часто мають практичні знання, якими готові ділитися, але організація камерної зустрічі розпорошена між чатами, таблицями та формами. Потенційному учаснику складно побачити доступні теми, перевірити вільні місця й не загубити деталі події. Організатору доводиться вручну рахувати заявки.

SkillBridge об’єднує цей процес:

- публічний каталог показує лише актуальні опубліковані зустрічі;
- пошук і фільтри працюють без перезавантаження сторінки;
- система контролює місткість і не дозволяє забронювати зайве місце;
- учасник може зареєструватися або скасувати участь;
- організатор створює, редагує та видаляє лише власні зустрічі;
- персональний кабінет показує організовані й заплановані події та коротку статистику;
- адміністративна панель дає команді повний контроль над даними.

## Головні можливості

### Для відвідувача

- каталог майбутніх зустрічей із пагінацією;
- пошук за назвою, коротким і повним описом;
- фільтри за категорією та онлайн/офлайн форматом;
- детальна сторінка з датою, місцем, тривалістю та кількістю місць;
- адаптивний інтерфейс для телефона, планшета й десктопа.

### Для авторизованого користувача

- реєстрація та вхід через стандартну Django Auth;
- бронювання і скасування участі через HTMX;
- створення зустрічі зі статусом «чернетка», «опубліковано» або «скасовано»;
- редагування та видалення власних зустрічей;
- dashboard із кількістю подій, учасників і майбутніх реєстрацій.

### Для адміністратора

- пошук, фільтри та date hierarchy для зустрічей;
- редагування заявок inline на сторінці зустрічі;
- autocomplete для користувачів та пов’язаних сутностей;
- оптимізований список через `list_select_related`.

## Технологічний стек

- **Backend:** Python 3.12, Django 5.2 LTS.
- **Database:** SQLite для локальної розробки; моделі сумісні з PostgreSQL.
- **Frontend:** semantic HTML5, custom CSS, Bootstrap 5.3.
- **Interactivity:** HTMX 2, Alpine.js 3, базовий JavaScript.
- **Static files:** WhiteNoise.
- **Quality:** Django TestCase, Coverage, Ruff, GitHub Actions.
- **Environment:** `.env`, Docker та Docker Compose.

## Архітектурні рішення

```text
skillbridge/                 налаштування, кореневі URL, ASGI/WSGI
workshops/
├── admin.py                 конфігурація Django Admin
├── forms.py                 форми й серверна валідація
├── models.py                моделі, QuerySet, індекси, constraints
├── selectors.py             read-запити та ORM-оптимізація
├── services.py              транзакційна бізнес-логіка
├── views.py                 HTTP-рівень і permissions
├── urls.py                  маршрути застосунку
├── tests.py                 модульні та інтеграційні тести
├── management/commands/     команда seed_demo
└── migrations/              схема бази даних
templates/                   Django templates і HTMX partials
static/                      CSS та JavaScript
```

Проєкт має один предметний Django app, бо домен поки компактний. При цьому логіку навмисно розділено за відповідальністю:

- `models.py` описує дані, constraints і повторно використовувані QuerySet-методи;
- `selectors.py` містить складніші read-запити, не перевантажуючи views;
- `services.py` містить зміну стану та правила реєстрації;
- `views.py` працює з HTTP, повідомленнями й вибором шаблонів;
- `forms.py` відповідає за валідацію введення та генерацію унікального slug.

## Модель даних

```text
User 1 ─────── N Workshop N ─────── 1 Category
  │                  │
  │                  │
  └──── N Enrollment N
```

- `Category` групує теми й має унікальний slug.
- `Workshop` належить організатору та категорії, містить статус, формат, місткість і дату.
- `Enrollment` поєднує учасника із зустріччю. `UniqueConstraint` гарантує одну заявку користувача на подію.
- Скасування участі не видаляє рядок, а змінює статус: це зберігає історію та дозволяє повторно активувати заявку.

## Django ORM та оптимізація запитів

Каталог — місце, де легко отримати N+1 проблему. Тому `WorkshopQuerySet.with_catalog_data()`:

```python
return self.select_related("category", "organizer").annotate(
    enrolled_count=Count(
        "enrollments",
        filter=Q(enrollments__status=Enrollment.Status.CONFIRMED),
    )
)
```

`select_related` робить SQL JOIN для ForeignKey і не виконує окремі запити для категорії та організатора кожної картки. Умовний `Count` рахує тільки активні реєстрації на рівні БД. Детальна сторінка використовує `prefetch_related` для зворотного зв’язку, а dashboard отримує пов’язані записи одним передбачуваним набором запитів.

Додано складені індекси:

- `(status, starts_at)` — для публічного каталогу майбутніх подій;
- `(category, starts_at)` — для фільтра за категорією та сортування;
- `(workshop, status)` — для підрахунку підтверджених учасників.

Реєстрація виконується всередині `transaction.atomic()` із `select_for_update()`. На PostgreSQL це блокує рядок зустрічі на час перевірки місткості та захищає від race condition, коли останнє місце одночасно бронюють двоє людей.

## Безпека й цілісність

- усі POST-форми мають CSRF token;
- зміна реєстрації дозволена лише POST-запитом;
- CRUD захищено `LoginRequiredMixin`;
- `OwnerRequiredMixin` повертає 403, якщо чужий користувач намагається редагувати подію;
- пароль обробляє стандартна система Django Auth;
- секрети читаються зі змінних середовища й не комітяться;
- `PROTECT` не дозволяє випадково видалити категорію, яку використовують зустрічі;
- database constraints страхують правила навіть поза рівнем форм.

## Швидкий запуск

Потрібні Python 3.12+ та Git.

```bash
git clone https://github.com/andrew-berezovskyi/Django-project.git
cd Django-project
python -m venv .venv
```

Активація середовища:

```bash
# Linux / macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Встановлення та запуск:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Відкрийте `http://127.0.0.1:8000/`. Демонстраційний користувач: `demo_mentor`, пароль: `DemoPass123!`.

Для доступу до `/admin/` створіть адміністратора:

```bash
python manage.py createsuperuser
```

### Змінні середовища

Скопіюйте `.env.example` у `.env` і змініть значення:

```env
DEBUG=True
SECRET_KEY=long-random-secret
ALLOWED_HOSTS=127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=
```

У production `DEBUG` має бути `False`, `SECRET_KEY` — випадковим секретом, а hosts/origins — реальними доменами.

### Docker

```bash
docker compose up --build
docker compose exec web python manage.py seed_demo
```

Сервіс буде доступний на `http://localhost:8000/`.

## Тести та якість коду

```bash
pip install -r requirements-dev.txt
python manage.py test
ruff check .
coverage run manage.py test
coverage report
```

Тести перевіряють моделі, кастомний QuerySet, пошук, HTMX partial, авторизацію, ownership, HTTP method restrictions, toggle-логіку та обмеження місткості. GitHub Actions запускає lint, system checks, перевірку міграцій і тести при кожному push та pull request.

## Що я вивчив і відпрацював

Під час розробки я поглибив розуміння того, як Django ORM перетворює ланцюжки QuerySet у SQL. Особливо корисним було порівняти `select_related` для JOIN-зв’язків і `prefetch_related` для окремого запиту з об’єднанням у Python, а також виконати агрегацію через `Count(..., filter=Q(...))` без циклів на рівні застосунку.

Окремий виклик — не допустити переповнення зустрічі. Просто порахувати місця і потім створити запис недостатньо: між цими діями інший запит може зайняти останнє місце. Тому бізнес-операція винесена у сервіс, обгорнута транзакцією та використовує row-level lock. SQLite ігнорує частину семантики `SELECT FOR UPDATE`, але підхід готовий для PostgreSQL.

На frontend я відпрацював progressive enhancement: основні форми й навігація працюють як звичайний HTML, а HTMX лише покращує досвід. Якщо JavaScript недоступний, каталог, фільтри та реєстрація все одно залишаються функціональними. Alpine.js використано тільки для локального UI-стану, де повноцінний JS framework був би зайвим.

Також проєкт допоміг відпрацювати:

- роботу з class-based і function-based views;
- permission checks і правильні HTTP-коди;
- idempotent management commands через `update_or_create`;
- міграції, database indexes і constraints;
- адаптивну верстку без готового дизайну;
- структуру GitHub-проєкту, CI та відтворюване локальне середовище.

## Можливі наступні кроки

- PostgreSQL і production-конфігурація;
- лист очікування для заповнених зустрічей;
- email-нагадування через Celery;
- календар `.ics`;
- завантаження обкладинок у S3-compatible storage;
- відгуки після завершеної події;
- локалізація інтерфейсу через Django i18n;
- end-to-end тести в Playwright.

---

## English version

SkillBridge is a fully functional educational Django project for discovering and organizing small community workshops. Visitors can browse and filter upcoming sessions. Registered users can reserve a seat, cancel an enrollment, and create, update, or delete their own workshops.

The application deliberately follows a server-rendered architecture. Django owns the business rules and renders semantic HTML, Bootstrap 5 provides the responsive layout, HTMX updates the catalog and enrollment action without full page reloads, and Alpine.js handles small pieces of local interface state. This provides a responsive experience without the operational and architectural overhead of a separate SPA and REST API.

## The problem it solves

People often have valuable practical knowledge but organize local learning sessions across group chats, spreadsheets, and unrelated forms. Participants cannot easily discover available topics or see whether a seat is still free. Organizers have to count applications manually.

SkillBridge brings the flow into one place:

- the public catalog contains only upcoming published workshops;
- live search and filters help visitors find a relevant session;
- capacity is enforced by the application service;
- participants can enroll or cancel;
- organizers manage only their own workshops;
- the dashboard summarizes organized and attended sessions;
- Django Admin provides operational control.

## Feature overview

- Public workshop catalog with pagination, search, category and format filters.
- Detail pages with schedule, location, host, capacity and availability.
- User signup, login and logout based on Django Auth.
- Full organizer CRUD with server-side validation.
- Transactional enrollment toggle with capacity protection.
- Personal dashboard and aggregate statistics.
- Responsive, accessible HTML/CSS interface designed from scratch.
- HTMX partial rendering with a normal HTML fallback.
- Demo seed command, automated tests, linting and CI.

## Stack

- Python 3.12 and Django 5.2 LTS
- SQLite locally, PostgreSQL-ready ORM design
- HTML5, CSS, Bootstrap 5.3
- HTMX 2, Alpine.js 3 and vanilla JavaScript
- WhiteNoise for static assets
- Django TestCase, Coverage and Ruff
- GitHub Actions, Docker and Docker Compose

## Code organization

The project keeps one domain app because the current domain is cohesive, while separating concerns inside it:

- `models.py` defines schema, constraints, indexes and reusable QuerySets;
- `selectors.py` contains optimized read paths;
- `services.py` contains transactional state-changing business operations;
- `forms.py` owns input validation and slug generation;
- `views.py` handles HTTP, permissions, messages and response selection;
- templates include small HTMX partials rather than duplicating whole pages.

## ORM choices

`select_related("category", "organizer")` prevents N+1 queries for catalog cards. A filtered database-level `Count` annotates each workshop with its confirmed enrollment total. `prefetch_related` is used for reverse relations on detail views, while compound indexes match the most frequent filters.

Enrollment is implemented with `transaction.atomic()` and `select_for_update()`. With PostgreSQL, locking the workshop row makes the capacity check and status update one safe unit of work, preventing two concurrent requests from taking the last seat.

## Local setup

```bash
git clone https://github.com/andrew-berezovskyi/Django-project.git
cd Django-project
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Demo credentials are `demo_mentor` / `DemoPass123!`.

## Running tests

```bash
pip install -r requirements-dev.txt
python manage.py test
ruff check .
coverage run manage.py test
coverage report
```

The test suite covers model behavior, optimized QuerySets, search, HTMX partial responses, authentication, ownership permissions, HTTP method restrictions, enrollment toggling and capacity limits. GitHub Actions performs linting, Django system checks, migration checks and coverage on every push and pull request.

## What I learned

This project deepened my understanding of how lazy QuerySets turn into SQL and how the choice between `select_related` and `prefetch_related` affects query count. I also practiced filtered aggregation, database constraints and indexes that correspond to real query patterns.

The most interesting backend problem was capacity safety. A read followed by a write is vulnerable to a race condition, so I moved the use case into a service and combined an atomic transaction with row locking. The result is easy to test and ready for a production PostgreSQL database.

On the frontend I practiced progressive enhancement. Core navigation and forms work with plain HTTP, while HTMX makes frequent actions feel immediate. Alpine.js is restricted to small UI states, avoiding unnecessary framework complexity.

## Roadmap

- PostgreSQL production settings
- waiting lists for full workshops
- scheduled email reminders with Celery
- `.ics` calendar exports
- object storage for cover images
- post-event reviews
- Django i18n localization
- Playwright end-to-end tests

## License

MIT. See [LICENSE](LICENSE).

