# GBU Resolve - Smart Grievance Management Portal

An impressive, dependency-free full-stack prototype for the **GBU IT Cell Intern Recruitment Screening Challenge**.

## Highlights

- Student grievance submission with auto-generated Ticket ID
- Secure ticket tracking using Ticket ID + submission email
- Admin login, dashboard, search, filters, metrics, and status updates
- Email notification outbox simulation for submission and status changes
- Ticket activity timeline and SLA-style target dates
- Rule-based GBU Assist with 20+ grievance FAQs and guidance
- Responsive, accessible, premium UI
- SQLite data model, validation, password hashing, rate limiting, and security headers
- Automated API tests

## Run locally

```bash
cd gbu_grievance_portal
python server.py
```

Open `http://127.0.0.1:8080`.

**Demo admin**

- Email: `admin@gbu.ac.in`
- Password: `Admin@123`

## Test

```bash
python -m unittest tests/test_api.py -v
```

## Project structure

```text
server.py             Dependency-free Python HTTP/API server
schema.sql            SQLite relational schema
static/index.html      Responsive single-page interface
static/styles.css      Design system and responsive styles
static/app.js          Client-side routing and API integration
tests/test_api.py      End-to-end API tests
docs/                  Architecture, database, user flow and submission docs
```

## Production upgrade path

For a production deployment, move sessions to Redis, use a university SSO provider, use a managed PostgreSQL database, upload files to object storage, connect a transactional email provider, add audit-log retention policies, and deploy behind HTTPS with a reverse proxy/WAF.


## Deployment
See `DEPLOYMENT.md`, `Dockerfile`, `render.yaml`, and `Procfile`.
