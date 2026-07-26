#!/usr/bin/env python3
"""GBU Grievance Portal - dependency-free Python + SQLite demo server."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "gbu_portal.db"
STATIC_DIR = ROOT / "static"
SCHEMA_PATH = ROOT / "schema.sql"
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8080"))

SESSIONS: dict[str, dict] = {}
RATE_BUCKETS: dict[str, list[float]] = {}

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
TICKET_RE = re.compile(r"^GBU-\d{4}-[A-Z0-9]{6}$")


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 210_000)
    return f"pbkdf2_sha256$210000${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        _, rounds, salt_hex, digest_hex = encoded.split("$", 3)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(rounds))
        return hmac.compare_digest(digest.hex(), digest_hex)
    except Exception:
        return False


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        admin = conn.execute("SELECT id FROM users WHERE email=?", ("admin@gbu.ac.in",)).fetchone()
        if not admin:
            conn.execute(
                "INSERT INTO users(email, full_name, password_hash, role, department) VALUES(?,?,?,?,?)",
                ("admin@gbu.ac.in", "IT Cell Administrator", hash_password("Admin@123"), "admin", "IT Cell"),
            )
        count = conn.execute("SELECT COUNT(*) AS c FROM grievances").fetchone()["c"]
        if count == 0:
            seed = [
                ("GBU-2026-A1B2C3", "Aarav Sharma", "aarav.student@gbu.ac.in", "22BCS1042", "School of ICT", "Academic", "High", "Incorrect internal marks", "Internal assessment marks do not match the evaluated answer sheet.", "In Progress"),
                ("GBU-2026-D4E5F6", "Meera Singh", "meera.student@gbu.ac.in", "23MBA031", "School of Management", "Hostel", "Medium", "Hostel Wi-Fi unavailable", "Wi-Fi has been unavailable on the third floor since yesterday.", "Pending"),
                ("GBU-2026-G7H8J9", "Kabir Khan", "kabir.student@gbu.ac.in", "21BARCH088", "School of Architecture", "Infrastructure", "Low", "Studio light replacement", "Two tube lights in Studio 4 need replacement.", "Resolved"),
            ]
            for row in seed:
                cur = conn.execute("""INSERT INTO grievances(ticket_id,student_name,student_email,enrollment_no,department,category,priority,subject,description,status,updated_at)
                                      VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (*row, utc_now()))
                conn.execute("INSERT INTO ticket_events(grievance_id,event_type,to_status,note,actor_email) VALUES(?,?,?,?,?)",
                             (cur.lastrowid, "created", row[-1], "Demo ticket created", "system@gbu.ac.in"))


def clean(value: object, max_len: int = 5000) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:max_len]


def generate_ticket_id(conn: sqlite3.Connection) -> str:
    year = datetime.now().year
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    for _ in range(20):
        code = "".join(secrets.choice(alphabet) for _ in range(6))
        ticket = f"GBU-{year}-{code}"
        if not conn.execute("SELECT 1 FROM grievances WHERE ticket_id=?", (ticket,)).fetchone():
            return ticket
    raise RuntimeError("Could not generate unique ticket")


def serialize_ticket(row: sqlite3.Row, include_private: bool = True) -> dict:
    d = dict(row)
    if not include_private:
        d.pop("id", None)
        d.pop("assigned_to", None)
    return d


class Handler(SimpleHTTPRequestHandler):
    server_version = "GBU-Portal/1.0"

    def translate_path(self, path: str) -> str:
        parsed = urlparse(path).path
        if parsed == "/":
            parsed = "/index.html"
        return str(STATIC_DIR / parsed.lstrip("/"))

    def end_headers(self) -> None:
        if urlparse(self.path).path in {"/", "/index.html", "/styles.css", "/app.js", "/sw.js"}:
            self.send_header("Cache-Control", "no-cache, must-revalidate")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Permissions-Policy", "geolocation=(), camera=(), microphone=()")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; connect-src 'self'")
        super().end_headers()

    def log_message(self, fmt: str, *args) -> None:
        print(f"[{self.log_date_time_string()}] {self.client_address[0]} {fmt % args}")

    def json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length > 1_000_000:
            raise ValueError("Payload too large")
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8"))

    def send_json(self, payload: dict | list, status: int = 200) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def rate_limited(self, limit: int = 60, window: int = 60) -> bool:
        now = time.time()
        key = self.client_address[0]
        bucket = [t for t in RATE_BUCKETS.get(key, []) if now - t < window]
        if len(bucket) >= limit:
            return True
        bucket.append(now)
        RATE_BUCKETS[key] = bucket
        return False

    def current_user(self) -> dict | None:
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        token = cookie.get("gbu_session")
        if not token:
            return None
        session = SESSIONS.get(token.value)
        if not session or session["expires"] < time.time():
            return None
        return session

    def require_admin(self) -> dict | None:
        user = self.current_user()
        if not user or user.get("role") != "admin":
            self.send_json({"error": "Admin authentication required"}, 401)
            return None
        return user

    def do_GET(self) -> None:
        if self.path.startswith("/api/"):
            return self.handle_api_get()
        return super().do_GET()

    def do_POST(self) -> None:
        if self.rate_limited(30, 60):
            return self.send_json({"error": "Too many requests. Please retry shortly."}, 429)
        return self.handle_api_post()

    def do_PATCH(self) -> None:
        if self.rate_limited(60, 60):
            return self.send_json({"error": "Too many requests."}, 429)
        return self.handle_api_patch()

    def handle_api_get(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        if path == "/api/health":
            return self.send_json({"status": "ok", "time": utc_now()})
        if path == "/api/session":
            user = self.current_user()
            return self.send_json({"authenticated": bool(user), "user": user})
        if path == "/api/public/stats":
            with db() as conn:
                rows = conn.execute("SELECT status, COUNT(*) c FROM grievances GROUP BY status").fetchall()
                trend_rows = conn.execute("SELECT category, COUNT(*) c FROM grievances GROUP BY category ORDER BY c DESC LIMIT 7").fetchall()
            metrics = {r["status"]: r["c"] for r in rows}
            total = sum(metrics.values())
            resolved = metrics.get("Resolved", 0)
            return self.send_json({"metrics": metrics, "resolution_rate": round(resolved / total * 100) if total else 0, "trend": [r["c"] for r in trend_rows] or [0]})
        if path.startswith("/api/grievances/"):
            ticket = clean(path.rsplit("/", 1)[-1], 30).upper()
            email = clean(qs.get("email", [""])[0], 200).lower()
            if not TICKET_RE.match(ticket) or not EMAIL_RE.match(email):
                return self.send_json({"error": "Valid Ticket ID and email are required"}, 400)
            with db() as conn:
                row = conn.execute("SELECT * FROM grievances WHERE ticket_id=? AND lower(student_email)=?", (ticket, email)).fetchone()
                if not row:
                    return self.send_json({"error": "We could not find a grievance with that ticket ID. Check the ID and email, then try again."}, 404)
                events = conn.execute("SELECT event_type,from_status,to_status,note,actor_email,created_at FROM ticket_events WHERE grievance_id=? ORDER BY id", (row["id"],)).fetchall()
            return self.send_json({"ticket": serialize_ticket(row, False), "events": [dict(x) for x in events]})
        if path == "/api/admin/tickets":
            if not self.require_admin():
                return
            status = clean(qs.get("status", [""])[0], 30)
            search = clean(qs.get("q", [""])[0], 100)
            sql = "SELECT * FROM grievances WHERE 1=1"
            params: list[str] = []
            if status:
                sql += " AND status=?"; params.append(status)
            if search:
                sql += " AND (ticket_id LIKE ? OR subject LIKE ? OR student_name LIKE ? OR enrollment_no LIKE ?)"
                term = f"%{search}%"; params.extend([term, term, term, term])
            sql += " ORDER BY CASE priority WHEN 'Urgent' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END, created_at DESC LIMIT 200"
            with db() as conn:
                rows = conn.execute(sql, params).fetchall()
                metrics = conn.execute("SELECT status, COUNT(*) c FROM grievances GROUP BY status").fetchall()
            return self.send_json({"tickets": [serialize_ticket(r) for r in rows], "metrics": {r["status"]: r["c"] for r in metrics}})
        if path == "/api/admin/outbox":
            if not self.require_admin():
                return
            with db() as conn:
                rows = conn.execute("SELECT n.*, g.ticket_id FROM notifications n JOIN grievances g ON g.id=n.grievance_id ORDER BY n.id DESC LIMIT 50").fetchall()
            return self.send_json({"notifications": [dict(r) for r in rows]})
        return self.send_json({"error": "Not found"}, 404)

    def handle_api_post(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            data = self.json_body()
        except (ValueError, json.JSONDecodeError):
            return self.send_json({"error": "Invalid JSON payload"}, 400)
        if path == "/api/grievances":
            fields = {
                "student_name": clean(data.get("student_name"), 120),
                "student_email": clean(data.get("student_email"), 200).lower(),
                "enrollment_no": clean(data.get("enrollment_no"), 50).upper(),
                "department": clean(data.get("department"), 120),
                "category": clean(data.get("category"), 60),
                "priority": clean(data.get("priority"), 20) or "Medium",
                "subject": clean(data.get("subject"), 180),
                "description": clean(data.get("description"), 4000),
            }
            missing = [k for k, v in fields.items() if not v]
            if missing:
                return self.send_json({"error": f"Missing required fields: {', '.join(missing)}"}, 400)
            if not EMAIL_RE.match(fields["student_email"]):
                return self.send_json({"error": "Please enter your university email address."}, 400)
            if len(fields["description"]) < 20:
                return self.send_json({"error": "Please describe the issue in at least 20 characters."}, 400)
            if fields["priority"] not in {"Low", "Medium", "High", "Urgent"}:
                return self.send_json({"error": "Invalid priority"}, 400)
            due_days = {"Urgent": 1, "High": 3, "Medium": 5, "Low": 7}[fields["priority"]]
            due_at = (datetime.now(timezone.utc) + timedelta(days=due_days)).replace(microsecond=0).isoformat()
            with db() as conn:
                ticket_id = generate_ticket_id(conn)
                cur = conn.execute("""INSERT INTO grievances(ticket_id,student_name,student_email,enrollment_no,department,category,priority,subject,description,due_at,updated_at)
                                      VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                                   (ticket_id, *fields.values(), due_at, utc_now()))
                gid = cur.lastrowid
                conn.execute("INSERT INTO ticket_events(grievance_id,event_type,to_status,note,actor_email) VALUES(?,?,?,?,?)",
                             (gid, "created", "Pending", "Grievance submitted successfully", fields["student_email"]))
                subject = f"GBU Grievance Submitted - {ticket_id}"
                body = f"Your grievance '{fields['subject']}' has been registered. Track it using {ticket_id}."
                conn.execute("INSERT INTO notifications(grievance_id,channel,recipient,subject,body,status,sent_at) VALUES(?,?,?,?,?,'sent',?)",
                             (gid, "email", fields["student_email"], subject, body, utc_now()))
            return self.send_json({"message": "Grievance submitted", "ticket_id": ticket_id, "due_at": due_at}, 201)
        if path == "/api/admin/login":
            email = clean(data.get("email"), 200).lower()
            password = str(data.get("password") or "")
            with db() as conn:
                user = conn.execute("SELECT * FROM users WHERE lower(email)=? AND role='admin'", (email,)).fetchone()
            if not user or not verify_password(password, user["password_hash"]):
                time.sleep(0.35)
                return self.send_json({"error": "Invalid credentials"}, 401)
            token = secrets.token_urlsafe(32)
            session = {"id": user["id"], "email": user["email"], "name": user["full_name"], "role": user["role"], "expires": time.time() + 8 * 3600}
            SESSIONS[token] = session
            payload = json.dumps({"message": "Logged in", "user": session}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Set-Cookie", f"gbu_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800")
            self.end_headers(); self.wfile.write(payload)
            return
        if path == "/api/admin/logout":
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
            token = cookie.get("gbu_session")
            if token:
                SESSIONS.pop(token.value, None)
            payload = b'{"message":"Logged out"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Set-Cookie", "gbu_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0")
            self.end_headers(); self.wfile.write(payload)
            return
        return self.send_json({"error": "Not found"}, 404)

    def handle_api_patch(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if not path.startswith("/api/admin/tickets/"):
            return self.send_json({"error": "Not found"}, 404)
        user = self.require_admin()
        if not user:
            return
        ticket_id = clean(path.rsplit("/", 1)[-1], 30).upper()
        try:
            data = self.json_body()
        except Exception:
            return self.send_json({"error": "Invalid JSON"}, 400)
        new_status = clean(data.get("status"), 30)
        note = clean(data.get("note"), 1000)
        if new_status not in {"Pending", "In Progress", "Resolved", "Closed"}:
            return self.send_json({"error": "Invalid status"}, 400)
        with db() as conn:
            row = conn.execute("SELECT * FROM grievances WHERE ticket_id=?", (ticket_id,)).fetchone()
            if not row:
                return self.send_json({"error": "Ticket not found"}, 404)
            resolved_at = utc_now() if new_status == "Resolved" else row["resolved_at"]
            conn.execute("UPDATE grievances SET status=?, updated_at=?, resolved_at=? WHERE id=?", (new_status, utc_now(), resolved_at, row["id"]))
            conn.execute("INSERT INTO ticket_events(grievance_id,event_type,from_status,to_status,note,actor_email) VALUES(?,?,?,?,?,?)",
                         (row["id"], "status_changed", row["status"], new_status, note or f"Status updated to {new_status}", user["email"]))
            subject = f"GBU Grievance Status Updated - {ticket_id}"
            body = f"Your grievance status changed from {row['status']} to {new_status}. {note}".strip()
            conn.execute("INSERT INTO notifications(grievance_id,channel,recipient,subject,body,status,sent_at) VALUES(?,?,?,?,?,'sent',?)",
                         (row["id"], "email", row["student_email"], subject, body, utc_now()))
        return self.send_json({"message": "Status updated", "ticket_id": ticket_id, "status": new_status})


def main() -> None:
    init_db()
    os.chdir(STATIC_DIR)
    print(f"GBU Grievance Portal running at http://{HOST}:{PORT}")
    print("Admin demo: admin@gbu.ac.in / Admin@123")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
