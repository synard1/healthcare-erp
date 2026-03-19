# Auth IAM & SaaS User Management Architecture

## Purpose
Establishing the centralized Identity Provider (SSO/IAM) and Multi-Tenant User Management system for the Hospital SaaS ERP, in accordance with the `PROJECT_RULES.md` and `backend-architect` skill guidelines.

## Service Boundaries
This module forms the "Mother Ship" (Kapal Induk) handling:
1. **Tenants (Hospitals)**: The root client entities.
2. **Users**: The individual operators belonging to a hospital or global superadmins.
3. **Auth**: The identity provider that authenticates users and issues JWTs containing claims (`user_id`, `hospital_id`, `role`).

## Database Architecture
- **PostgreSQL** via async asyncpg.
- **SQLAlchemy 2.0** models.
- **Multi-Tenancy**: Column-level isolation. All transactional models will inherit a mixin or explicitly define `hospital_id` with `ON DELETE CASCADE`. All queries must filter by `hospital_id`.

## Domain-Driven Design (DDD) Folders
```text
app/
├── core/
│   ├── config.py         # AppSettings, Env Vars
│   ├── database.py       # AsyncEngine, Session local
│   ├── security.py       # Passwords (bcrypt), JWT signature
│   ├── exceptions.py     # Global exception handlers
│   └── dependencies.py   # DI: get_db, get_current_user
├── domain/
│   ├── tenants/
│   │   ├── models.py     # Hospital model
│   │   ├── schemas.py    # Pydantic validation
│   │   ├── services.py   # Business logic
│   │   └── router.py     # FastAPI endpoints
│   ├── users/
│   │   ├── models.py     # User model
│   │   ├── schemas.py
│   │   ├── services.py
│   │   └── router.py
│   └── auth/
│       ├── schemas.py    # Token schemas, Login credentials
│       ├── services.py   # Auth logic
│       └── router.py     # /login, /refresh endpoints
└── main.py               # FastAPI app application entrypoint
```

## Security & Auth Flow
- Login provides `email` & `password`.
- Backend validates and returns `access_token` (JWT).
- JWT Payload: `{"sub": user_id, "hospital_id": hospital_id, "role": role}`.
- Authenticated endpoints use `get_current_active_user` dependency which extracts identity.
- Data access is naturally filtered by `current_user.hospital_id`.
