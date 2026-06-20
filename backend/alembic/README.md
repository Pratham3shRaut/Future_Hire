# Migrations

```bash
# autogenerate after model changes
alembic revision --autogenerate -m "describe change"

# apply
alembic upgrade head

# roll back one
alembic downgrade -1
```

The initial schema is generated from `app/models`. Run autogenerate once a
Postgres instance is available (`docker compose up db`), then commit the
produced version file.
