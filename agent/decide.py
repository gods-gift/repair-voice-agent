"""Agent 3: tomorrow's schedule.

Plain rules, not a language model. A schedule must be correct and repeatable, and each
reason must match what the code really did."""
from . import rules


def build_schedule(store, results):
    decisions = []

    def decide(subject, decision, reason, human=None):
        store.log_decision("decision_agent", subject, decision, reason, human)
        decisions.append({"subject": subject, "decision": decision, "reason": reason, "human": human is not None})

    # 1. Booked visits, using how each call ended.
    for r in results:
        visit, outcome, reason = r["visit"], r["outcome"], r["reason"]
        if outcome in ("confirmed", "rescheduled"):
            store.set_schedule_status(visit, "confirmed", reason)
            decide(visit, "keep on schedule", reason)
        elif outcome == "cancelled":
            decide(visit, "slot freed", reason)
        else:
            # Hold the slot: do not send a technician, and do not give it away before a human decides.
            store.set_schedule_status(visit, "held", reason)
            decide(visit, "slot held for human", reason)  # the call already created the human case

    # 2. Free slots go to the waiting list, longest wait first.
    for w in store.waiting():
        if rules.is_danger(w["problem"]):
            store.set_waiting_status(w["id"], "human")
            decide(w["id"], "sent to human", f"Safety risk: \"{w['problem']}\"", human="urgent")
            continue
        for slot, tech in store.free_slots():
            if w["preferred_slot"] not in (None, slot):
                continue
            wish = "matches the wanted time" if w["preferred_slot"] else "any time is fine"
            reason = f"Waiting since {w['waiting_since']:%d %b}, {wish}"
            if store.offer_slot(w["customer_id"], slot, tech, reason):
                store.set_waiting_status(w["id"], "offered")
                decide(w["id"], f"offered {slot} with {tech}", reason)
                break
        else:
            decide(w["id"], "stays on waiting list", f"No free slot at {w['preferred_slot'] or 'any time'}")
    return decisions
