"""Database access. PostgreSQL: facts and bookings. MongoDB: conversations and decision logs."""
import json
from datetime import date, datetime, timedelta, timezone

import psycopg
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from pymongo import MongoClient

from .config import MONGO_URL, POSTGRES_URL, ROOT, SLOTS

PRIORITY = {"urgent": 1, "unclear": 2, "no_answer": 3, "system_error": 3, "do_not_call": 4, "question": 5}


class Store:
    def __init__(self):
        self.pg = psycopg.connect(POSTGRES_URL, autocommit=True, row_factory=dict_row)
        self.mongo = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000).repair
        self.day = date.today() + timedelta(days=1)

    # ---------- setup ----------
    def reset(self):
        """Create the tables again and load the mock data."""
        mock = json.loads((ROOT / "data/mock.json").read_text(encoding="utf-8"))
        with self.pg.transaction():
            self.pg.execute((ROOT / "db/schema.sql").read_text(encoding="utf-8"))
            for t in mock["technicians"]:
                self.pg.execute("INSERT INTO technicians VALUES (%s, %s)", (t["id"], t["name"]))
            for i, v in enumerate(mock["visits"]):
                cid = "C-" + v["id"]
                self.pg.execute("INSERT INTO customers (id, name, phone) VALUES (%s, %s, %s)",
                                (cid, v["name"], f"+91-00000-000{i:02}"))
                self.pg.execute("INSERT INTO visits VALUES (%s, %s, %s, %s, %s, %s)",
                                (v["id"], cid, v["tech"], self.day, v["slot"], v["appliance"]))
                self.pg.execute("INSERT INTO schedule (visit_date, technician_id, slot, customer_id, visit_id) "
                                "VALUES (%s, %s, %s, %s, %s)", (self.day, v["tech"], v["slot"], cid, v["id"]))
            for i, w in enumerate(mock["waiting"]):
                cid = "C-" + w["id"]
                self.pg.execute("INSERT INTO customers (id, name, phone) VALUES (%s, %s, %s)",
                                (cid, w["name"], f"+91-00000-001{i:02}"))
                self.pg.execute("INSERT INTO waiting_list VALUES (%s, %s, %s, %s, %s, %s)",
                                (w["id"], cid, w["appliance"], w["problem"], w["slot"],
                                 date.today() - timedelta(days=w["since"])))
        self.mongo.calls.drop()
        self.mongo.decisions.drop()

    # ---------- PostgreSQL ----------
    def visits(self):
        return self.pg.execute(
            "SELECT v.id, v.customer_id, v.slot, v.appliance, c.name, c.do_not_call "
            "FROM visits v JOIN customers c ON c.id = v.customer_id "
            "ORDER BY length(v.id), v.id").fetchall()

    def save_response(self, visit_id, attempt, key, result):
        self.pg.execute("INSERT INTO call_responses (visit_id, attempt, key_pressed, result) "
                        "VALUES (%s, %s, %s, %s)", (visit_id, attempt, key, result))

    def set_do_not_call(self, customer_id):
        self.pg.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", (customer_id,))

    def set_visit_status(self, visit_id, status):
        self.pg.execute("UPDATE visits SET status = %s WHERE id = %s", (status, visit_id))

    def set_schedule_status(self, visit_id, status, reason):
        self.pg.execute("UPDATE schedule SET status = %s, reason = %s WHERE visit_id = %s", (status, reason, visit_id))

    def release_slot(self, visit_id):
        self.pg.execute("DELETE FROM schedule WHERE visit_id = %s", (visit_id,))

    def free_slots(self):
        """[(slot, technician_id)] still open tomorrow, earliest first."""
        taken = {(r["slot"], r["technician_id"]) for r in self.pg.execute(
            "SELECT slot, technician_id FROM schedule WHERE visit_date = %s", (self.day,))}
        techs = [r["id"] for r in self.pg.execute("SELECT id FROM technicians ORDER BY id")]
        return [(s, t) for s in SLOTS for t in techs if (s, t) not in taken]

    def move_visit(self, visit_id, slot):
        """Move a visit to `slot` with any free technician. False if the slot is full.

        We do not check and then write: the UNIQUE constraint decides, so two calls
        asking for the last place at the same moment cannot both get it."""
        now = self.pg.execute("SELECT slot FROM schedule WHERE visit_id = %s", (visit_id,)).fetchone()
        if now["slot"] == slot:
            return True
        for free, tech in self.free_slots():
            if free != slot:
                continue
            try:
                self.pg.execute("UPDATE schedule SET technician_id = %s, slot = %s WHERE visit_id = %s",
                                (tech, slot, visit_id))
                return True
            except UniqueViolation:
                continue  # someone took it first; try the next technician
        return False

    def waiting(self):
        return self.pg.execute(
            "SELECT w.*, c.name FROM waiting_list w JOIN customers c ON c.id = w.customer_id "
            "WHERE w.status = 'waiting' AND NOT c.do_not_call ORDER BY waiting_since").fetchall()

    def set_waiting_status(self, waiting_id, status):
        self.pg.execute("UPDATE waiting_list SET status = %s WHERE id = %s", (status, waiting_id))

    def offer_slot(self, customer_id, slot, tech, reason):
        """Reserve a freed slot for a waiting customer. False if it was just taken."""
        try:
            self.pg.execute(
                "INSERT INTO schedule (visit_date, technician_id, slot, customer_id, status, reason) "
                "VALUES (%s, %s, %s, %s, 'offered', %s)", (self.day, tech, slot, customer_id, reason))
            return True
        except UniqueViolation:
            return False

    def schedule(self):
        return self.pg.execute((ROOT / "db/queries.sql").read_text(encoding="utf-8")).fetchall()

    # ---------- MongoDB ----------
    def save_call(self, doc):
        self.mongo.calls.insert_one({**doc, "saved_at": datetime.now(timezone.utc)})

    def log_decision(self, agent, subject, decision, reason, human=None):
        """human: None, or the kind of case (a key of PRIORITY)."""
        self.mongo.decisions.insert_one({
            "agent": agent, "subject": subject, "decision": decision, "reason": reason,
            "sent_to_human": human is not None, "kind": human, "priority": PRIORITY.get(human),
            "at": datetime.now(timezone.utc)})

    def human_cases(self):
        return list(self.mongo.decisions.find({"sent_to_human": True}, {"_id": 0}).sort("priority", 1))
