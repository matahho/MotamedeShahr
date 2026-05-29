# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

**Run the project:**
```bash
docker-compose up -d
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py createsuperuser
```

**Tests:**
```bash
# All tests with coverage (from src/)
pytest --cov=src src/

# Single app
pytest products/ -v

# Single test file
pytest products/tests/test_views.py -v
```

**Lint & format:**
```bash
flake8 src/
black src/
pre-commit run --all-files
```

**Build & deploy:**
```bash
bash build.sh  # docker-compose down → up --build → migrate → collectstatic
```

**Django management (inside container):**
```bash
docker-compose exec web python manage.py <command>
```

## Architecture

Django monolith with server-rendered templates. No SPA framework—frontend is Django templates + vanilla JS.

**Core data flow:** Users browse categories → complete a versioned questionnaire → answers filter products by JSON attributes → view recommended products.

### Django Apps

- **`accounts/`** — Custom `User` model extending `AbstractUser`. JWT auth via SimpleJWT. API under `/accounts/api/v1/`.
- **`products/`** — `Category`, `Product`, and `ProductImage` models. Products have a JSON `attributes` field and a JSON `tags` field. `Product.attractiveness` is a red/yellow/green enum. Products are filtered by matching questionnaire answer `product_filter` JSON against product attributes.
- **`questionnaires/`** — `Questionnaire` (versioned, tied to a `Category`) → `Question` → `QuestionOption`. `QuestionnaireSession` tracks anonymous or authenticated progress (status: Abandoned/In Progress/Completed). `Answer` stores selected `QuestionOption` objects per session.
- **`core/`** — Settings (`base.py`, `local.py`, `test.py`), root URL config, DRF routers.

### URL Structure

```
/                                              → category selection
/results/<session_uuid>/                       → filtered product grid
/product/<product_uuid>/                       → product detail
/questionnaires/product-questionnaires/<session_uuid>/  → questionnaire form
/accounts/api/v1/                              → user API
```

### Settings

Three settings modules under `core/settings/`: `base.py` (shared), `local.py` (dev), `test.py` (uses a separate DB). Set via `DJANGO_SETTINGS_MODULE`.

### Frontend

Templates live in `./frontend/templates/`, static assets in `./frontend/static/`. Each page has a paired CSS and JS file under `pages/` subdirectories. The `base.html` template is the layout root.

### CI/CD

GitHub Actions pipeline: **lint → test → deploy** (deploy only on `main`). Tests run against a PostgreSQL 15 service container with `DJANGO_SETTINGS_MODULE=core.settings.test`. Exit code 5 (no tests collected) is treated as success.

## Testing Conventions

### Structure
Tests are class-based using plain pytest classes (no `unittest.TestCase`). Each view or feature gets its own test class. The URL under test is stored as a class-level constant so tests don't repeat it:

```python
class TestCategoryView:
    url_name = "products:category-selection"

    @pytest.mark.django_db()
    def test_...(self, ...):
        ...
```

`@pytest.mark.django_db()` is placed on each individual test method, not on the class.

### Naming Convention
Test method names follow a three-part camelCase pattern separated by underscores:

```
test_<context>_<action>_<expectedOutcome>
```

- **context** — the state or precondition before the action (`categoryExists`, `questionnaireSessionDoesNotExists`)
- **action** — what is called or triggered (`getCategories`, `tryToAnswerIt`)
- **expectedOutcome** — what should result (`allCategoriesListed`, `404Retured`)

Examples:
```python
test_categoryExists_getCategories_allCategoriesListed
test_questionnaireSessionDoesNotExists_tryToAnswerIt_404Retured
test_categoryWithoutAnyQuestionnaire_categoryQuestionnaireCalled_notFoundReturned
```

### Fixtures
Fixtures live in `<app>/tests/fixtures.py` and are registered globally in `src/conftest.py` via `pytest_plugins`. Each app owns its own fixtures:

- `accounts/tests/fixtures.py` — `user`, `api_client_without_auth_header` (Django `Client()`)
- `products/tests/fixtures.py` — `category`, `product`
- `questionnaires/tests/fixtures.py` — `questionnaire`, `question`, `question_without_options`, `in_progress_questionnaire_session`

Use `model_bakery.baker.make(...)` for quick object creation when exact field values don't matter. Use `Model.objects.create(...)` with explicit UUIDs and values when the test asserts specific data.

### Snapshot Testing
Use `snapshottest` (the `snapshot` fixture) to pin response bodies that would otherwise require brittle string assertions. Call it after asserting the status code:

```python
def test_...(self, ..., snapshot):
    response = api_client_without_auth_header.post(...)
    assert response.status_code == 404
    snapshot.assert_match(response.content)
```

Generate or update snapshots by running:
```bash
pytest -k <test_path> --snapshot-update
```

Snapshots are stored in `<app>/tests/snapshots/`. Commit them alongside the test. Only run `--snapshot-update` when a response change is intentional.

### Environment
`pytest-dotenv` loads `.env` automatically from the project root (configured in `setup.cfg` via `env_files = .env`), so tests work identically from the CLI, PyCharm gutter, or CI.