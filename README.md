# SkillBridge

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

[![CI](https://github.com/andrew-berezovskyi/SkillBridge/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-berezovskyi/SkillBridge/actions/workflows/ci.yml)

SkillBridge is a server-rendered Django application for discovering and organizing small community workshops. Visitors can find an upcoming session, participants can reserve a place, and organizers can manage their own workshops. The interface is in Ukrainian.

## Features

- **Discover workshops:** Browse upcoming published sessions with pagination, text search, category and format filters, and workshop details.
- **Attend a session:** Sign up, log in, and enroll or cancel an enrollment. The service checks workshop capacity and keeps enrollment history.
- **Organize workshops:** Create a draft, publish or cancel a workshop, and edit or delete your own workshops.
- **Track activity:** The dashboard summarizes upcoming enrollments, organized workshops, and attendance counts. Django Admin provides category, workshop, and enrollment management.

## Stack and architecture

Python 3.12 and Django 5.2.6 power the backend. The checked-in configuration uses SQLite. Django templates render HTML with Bootstrap 5.3.8. HTMX 2.0.7 updates the catalog and enrollment controls, Alpine.js 3.14.9 handles local UI state, and core navigation and forms also support normal browser requests.

| Path | Responsibility |
| --- | --- |
| [`skillbridge/`](skillbridge/) | Django settings, routes, WSGI, and ASGI entry points |
| [`workshops/models.py`](workshops/models.py) | Categories, workshops, enrollments, indexes, constraints, and reusable QuerySets |
| [`workshops/selectors.py`](workshops/selectors.py) | Query composition and optimized read paths |
| [`workshops/services.py`](workshops/services.py) | Transactional enrollment and capacity checks |
| [`workshops/views.py`](workshops/views.py) and [`forms.py`](workshops/forms.py) | HTTP handling, permissions, and server-side input validation |
| [`templates/`](templates/) and [`static/`](static/) | Page templates, HTMX partials, styles, and JavaScript |

A workshop belongs to an organizer and a category. An enrollment connects a user to a workshop, with one enrollment row per user and workshop. Cancelling changes its status so a user can enroll again. The catalog uses `select_related` and a filtered database-level count of confirmed enrollments. Enrollment updates run inside `transaction.atomic()`. The service calls `select_for_update()` for databases that support row locks. SQLite is the supplied development database and does not provide those row locks.

## Run locally

Use Git and Python 3.12. Clone the repository and create a virtual environment.

```bash
git clone https://github.com/andrew-berezovskyi/SkillBridge.git
cd SkillBridge
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on Linux or macOS, or `.\.venv\Scripts\Activate.ps1` in PowerShell. Then run from the repository root.

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open [the workshop catalog](http://127.0.0.1:8000/). The optional demo command creates categories, workshops, and throwaway demo accounts. Use the credentials printed by the command for local testing. Run `python manage.py createsuperuser` to create a personal local admin account, then open [Django Admin](http://127.0.0.1:8000/admin/).

Copy [`.env.example`](.env.example) to `.env` to override local settings. Django loads `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS` from the process environment or that file. Keep secrets out of version control.

### Docker

```bash
docker compose up --build
```

In a second terminal, optionally load the demo data with `docker compose exec web python manage.py seed_demo`. The development container publishes [port 8000](http://localhost:8000/) and bind-mounts the repository.

## Tests

```bash
python -m pip install -r requirements-dev.txt
ruff check .
python manage.py check
python manage.py test
coverage run manage.py test
coverage report
```

The [test suite](workshops/tests.py) covers model behavior, catalog filters, HTMX partials, authentication and ownership, method restrictions, enrollment toggling, and capacity limits. The [CI workflow](.github/workflows/ci.yml) adds a migration check and a coverage threshold. CI checks for missing migrations, applies them to a clean SQLite database, and enforces the coverage threshold.

## Project status

This educational project exercises Django ORM query design, database constraints, form validation, progressive enhancement, and transactional updates. The Docker service provides a development environment. A PostgreSQL deployment, waitlists, email reminders, calendar export, localization, and end-to-end browser tests are prospective work.

## License

The project’s original code and documentation in this and later Apache-licensed revisions are available under the [Apache License 2.0](LICENSE). The [original MIT license](LICENSES/MIT-2026.txt) remains in effect for copies previously distributed under MIT. See [NOTICE](NOTICE) and [Third-party notices](THIRD_PARTY_NOTICES.md) for attribution and separate terms.
