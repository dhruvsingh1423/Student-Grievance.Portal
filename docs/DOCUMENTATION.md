# GBU Resolve - Solution Documentation

## 1. Executive summary

GBU Resolve is a student-first grievance management and ticket tracking system. It lets students submit grievances online, receive a unique Ticket ID, track progress, and receive email notifications. Authorized staff use an admin dashboard to search, prioritize, update, and resolve tickets.

The solution emphasizes simplicity, transparency, security, responsiveness, and practical feasibility.

## 2. Problem statement

Students need a reliable channel to raise academic, administrative, hostel, fee, infrastructure, IT, safety, and other concerns. Informal channels create uncertainty, duplicate follow-ups, no ownership, and no reliable status visibility. The portal converts each concern into a traceable case with a permanent Ticket ID and chronological event history.

## 3. Requirement coverage

| Required capability | Implementation |
|---|---|
| Student grievance form | Responsive structured form with validation |
| Unique Ticket ID | `GBU-YYYY-XXXXXX`, cryptographically random suffix |
| Track status | Ticket ID + submission email verification |
| Admin dashboard | Metrics, queue, search, filters, inline updates |
| Status management | Pending, In Progress, Resolved, Closed |
| Search by Ticket ID | Student tracking and admin global search |
| Email notifications | Notification outbox records on submit and update |
| Responsive design | Desktop, tablet and mobile breakpoints |

## 4. Architecture

```text
Browser (Student/Admin)
        |
        | HTTPS / JSON REST
        v
Python Application Server
  - Static frontend delivery
  - Validation and authorization
  - Ticket workflow service
  - Notification outbox
        |
        v
SQLite (prototype)
  - users
  - grievances
  - ticket_events
  - attachments
  - notifications
```

The prototype deliberately uses only Python standard-library components for easy evaluation. A production version can replace SQLite with PostgreSQL and the in-memory session store with Redis without changing the user experience.

## 5. Database design

### Main entities

- **users**: administrators, resolvers, and future student accounts
- **grievances**: the master ticket record
- **ticket_events**: immutable chronological history
- **attachments**: metadata for supporting evidence
- **notifications**: email/SMS/in-app outbox

### Relationships

- One grievance has many ticket events.
- One grievance has many attachments.
- One grievance has many notifications.
- One staff user can be assigned many grievances.

### Important constraints

- Unique email for each user.
- Unique Ticket ID for each grievance.
- Controlled values for role, status, priority, and notification channel.
- Foreign keys and useful query indexes.

## 6. User flows

### Student submission

1. Student opens the portal.
2. Student selects **Submit**.
3. Student enters identity, department, category, priority, subject, and description.
4. Server validates and sanitizes input.
5. Server generates a unique Ticket ID and SLA target date.
6. Ticket and initial event are stored transactionally.
7. Confirmation email is written to the notification outbox.
8. Ticket ID is shown immediately.

### Student tracking

1. Student opens **Track**.
2. Student enters Ticket ID and original email.
3. Server validates both values and finds a matching ticket.
4. Portal shows status, metadata, target date, and event timeline.

### Admin resolution

1. Admin signs in.
2. Dashboard shows status metrics and prioritized queue.
3. Admin searches or filters tickets.
4. Admin opens a ticket and changes status with a note.
5. The system records an immutable event and notification.
6. Student receives a status-update email.

## 7. UI design system

The interface uses a calm university-grade visual language:

- Deep navy for trust and administration
- Blue-to-cyan gradient for digital services and progress
- White cards with soft shadows for clarity
- Green, amber, blue, and gray status colors
- Large editorial headings with compact operational components
- Responsive layouts and touch-friendly controls

Primary screens:

1. Landing page with key value proposition and system health summary
2. Student grievance submission page
3. Ticket tracking and timeline page
4. Admin login page
5. Admin metrics and ticket queue
6. Floating AI assistance panel

## 8. Security design

- PBKDF2-SHA256 password hashing with per-user random salt
- HttpOnly, SameSite session cookie
- Input length limits and allow-list validation
- Parameterized SQL queries
- Per-IP request rate limiting
- Security response headers including CSP, clickjacking prevention, MIME sniffing protection, and restrictive permissions policy
- Ticket tracking requires both Ticket ID and matching email
- No sensitive exception details returned to clients

Production additions should include HTTPS-only cookies, SSO/MFA, CSRF tokens, centralized audit logs, file malware scanning, encryption-at-rest, secret management, and scheduled penetration testing.

## 9. Innovative features

- **SLA-aware prioritization**: target dates are assigned from priority level.
- **Immutable activity timeline**: every meaningful state change becomes a traceable event.
- **AI-style assistant**: guides students and reduces incomplete submissions.
- **Smart admin insight**: highlights complaint-category trends.
- **Privacy-first ticket lookup**: prevents Ticket ID-only data exposure.
- **Notification outbox pattern**: reliable foundation for email retries and provider integration.
- **Future escalation engine**: automatically alert department heads when SLA risk is high.
- **Resolution confirmation**: future option for students to confirm closure or reopen within a limited window.
- **Anonymous safety reporting**: controlled workflow for sensitive categories.
- **Analytics dashboard**: identify recurring infrastructure or service problems, not just individual tickets.

## 10. Evaluation strategy

- **Problem understanding**: end-to-end workflow maps directly to the challenge.
- **Creativity**: combines transparency, AI assistance, SLA risk, and trend insights.
- **Technical approach**: normalized schema, REST endpoints, secure authentication, audit events.
- **Documentation quality**: this document, source comments, schema, tests, and screenshots.
- **Practical feasibility**: runs with one command and no third-party dependency.
- **Presentation**: premium, responsive interface with realistic seeded data.

## 11. Demo script for screening presentation

1. Open the landing page and explain the student-first approach.
2. Submit a sample grievance and copy the generated Ticket ID.
3. Track the ticket using the same email and show the event timeline.
4. Open the admin dashboard with the demo account.
5. Search the new ticket, change status to **In Progress**, and add a note.
6. Return to tracking and refresh to show the new status and activity event.
7. Explain email outbox, security controls, database entities, and production upgrade path.

## 12. Conclusion

GBU Resolve is more than a form: it is a transparent case-management workflow. The prototype demonstrates the required functionality while remaining easy to run, review, extend, and deploy.
