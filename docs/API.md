# API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/grievances` | Create grievance |
| GET | `/api/grievances/{ticket}?email=...` | Track grievance |
| POST | `/api/admin/login` | Admin login |
| POST | `/api/admin/logout` | Admin logout |
| GET | `/api/session` | Session status |
| GET | `/api/admin/tickets` | Search/filter admin queue |
| PATCH | `/api/admin/tickets/{ticket}` | Update status and note |
| GET | `/api/admin/outbox` | Review simulated email outbox |
