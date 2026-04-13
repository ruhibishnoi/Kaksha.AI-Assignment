# Assignment B — Teacher Dashboard & Explorable Explanation

## Stack
- **Backend:** FastAPI + SQLite + SQLAlchemy
- **Frontend:** React + Vite

## Backend features
- `GET /students` with optional name and grade filters
- student average score computed efficiently via grouped aggregation subquery
- `GET /students/{id}/assessments` grouped by subject
- `GET /students/{id}/notes` ordered by most recent
- `POST /students/{id}/notes` with idempotency-style duplicate protection using a content hash
- `GET /config` returning a flat key-value map
- realistic seed data inserted on startup

## Frontend features
- overview page with **instant client-side filtering**, which avoids unnecessary backend calls and scales better for a few hundred students
- detail page with **independent loading states** for assessments and notes
- optimistic note submission with rollback on failure
- submit button locking to prevent repeated rapid submissions
- runtime configuration support via `/config`
- explorable explanation route for **Normal Distribution**

## Run backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```

## Run frontend
```bash
cd frontend
npm install
npm run dev
```

## README discussion points
### 1) Multiple teachers editing the same student
Currently, the app supports concurrent writes at the database level, but it does not implement realtime synchronization or conflict-aware collaborative editing. If extended, I would add:
- note versioning / revision IDs
- websocket or SSE updates for live refresh
- optimistic concurrency control for edits
- audit trail by teacher identity

### 2) Data fetching decisions
The student detail page fetches assessments and notes independently so one section can render even if the other is still loading or temporarily fails. This reduces perceived latency and matches the requirement that each section should render as soon as possible.

### 3) Extending SchoolConfig for role-based visibility
I would split configuration into:
- global school config
- role config (e.g. `department_head`)
- user overrides

A simple approach would be a `FeatureFlags` table with columns like `feature_key`, `scope_type`, `scope_id`, and `enabled`.
