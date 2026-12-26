"""Run the full day: 10 calls, then tomorrow's schedule. Writes results/."""
import json
import sys

from agent.config import ROOT
from agent.graph import build_day_graph
from agent.llm import Brain
from agent.phone import ScriptedPhone
from agent.store import Store

sys.stdout.reconfigure(encoding="utf-8")


def table(rows, columns):
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    return "\n".join(lines + ["| " + " | ".join(str(r[c]) for c in columns) + " |" for r in rows])


def main():
    mock = {v["id"]: v for v in json.loads((ROOT / "data/mock.json").read_text(encoding="utf-8"))["visits"]}
    store = Store()
    store.reset()
    day = build_day_graph(store, Brain(), lambda v: ScriptedPhone(mock[v["id"]]["key"], mock[v["id"]]["says"]))
    end = day.invoke({"queue": store.visits()}, {"run_name": "full day", "recursion_limit": 50})

    schedule = table(store.schedule(), ["technician", "slot", "customer", "status", "reason"])
    decisions = table(end["decisions"], ["subject", "decision", "reason"])
    human = table(store.human_cases(), ["priority", "kind", "subject", "reason"])
    print(f"\nTOMORROW'S SCHEDULE (PostgreSQL)\n{schedule}\n\nDECISIONS\n{decisions}\n\nSENT TO A HUMAN (MongoDB)\n{human}")

    # The 8 test cases: compare the databases with what we expected before the run.
    booked = {r["visit_id"]: r["slot"] for r in store.pg.execute("SELECT visit_id, slot FROM schedule")}
    status = {r["id"]: r["status"] for r in store.pg.execute("SELECT id, status FROM visits")}
    humans = {c["subject"] for c in store.human_cases()}
    cases, calls = [], ["# The calls\n"]
    for vid, v in sorted(mock.items(), key=lambda x: (x[1]["test_case"] or 99, x[0])):
        call = store.mongo.calls.find_one({"visit_id": vid})
        got = {"status": status[vid], "slot": booked.get(vid), "human": vid in humans}
        cases.append({"case": v["test_case"] or "extra", "customer does": v["behaviour"], "visit": vid,
                      "visit status": got["status"], "slot": got["slot"] or "freed",
                      "human": "yes" if got["human"] else "no", "why": call["reason"],
                      "as expected": "yes" if got == v["expect"] else f"NO, expected {v['expect']}"})
        calls.append(f"## {vid}: {v['behaviour']}\n")
        for line in call["transcript"]:
            (who, text), = line.items()
            text = text or ("no answer" if who == "customer_key" else "silence")
            calls.append(f"- **{'Agent' if who == 'agent' else 'Customer'}:** "
                         f"{'pressed ' + text if who == 'customer_key' and text != 'no answer' else text}")
        calls.append(f"\nExtracted JSON: `{json.dumps(call['extracted'], ensure_ascii=False)}`\n")
    result = table(cases, list(cases[0]))
    print(f"\nTEST CASES\n{result}")

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "test_cases.md").write_text(f"# Results for the 8 test cases\n\n{result}\n", encoding="utf-8")
    (out / "schedule.md").write_text(
        f"# Tomorrow's schedule\n\nFrom `db/queries.sql`:\n\n{schedule}\n\n# Decisions\n\n{decisions}\n\n"
        f"# Sent to a human\n\nFrom `db/queries.mongodb.js`:\n\n{human}\n", encoding="utf-8")
    (out / "calls.md").write_text("\n".join(calls), encoding="utf-8")
    doc = store.mongo.calls.find_one({"visit_id": "V2"})
    (out / "mongodb_document.json").write_text(json.dumps(doc, default=str, ensure_ascii=False, indent=2), encoding="utf-8")
    return all(c["as expected"] == "yes" for c in cases)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
