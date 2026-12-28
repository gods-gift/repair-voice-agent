"""The LangGraph part.

call_graph: one phone call.  calling_agent -> detail_agent <-> faq / check_slot -> human_handoff -> save_call
day_graph:  the whole day.   next_visit -> make_call (loop over all visits) -> decision_agent
"""
import operator
from typing import Annotated, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from . import rules
from .config import MAX_DIALS, MAX_TURNS, SLOTS, SLOT_WORDS
from .decide import build_schedule
from .times import read_time

MENU = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."


class CallState(TypedDict, total=False):
    visit: dict
    dials: int
    turns: int
    details: dict                 # problem, landmark, slot
    prompt: str                   # what the detail agent says next
    question: Optional[str]
    wants_change: bool            # the customer asked for another time
    next: str                     # where the router goes
    outcome: str                  # confirmed, rescheduled, cancelled or on_hold
    reason: str
    human_kind: Optional[str]
    transcript: Annotated[list, operator.add]


def build_call_graph(store, brain):
    def phone_of(config):
        return config["configurable"]["phone"]

    # ---------- agent 1 ----------
    def calling_agent(state, config):
        phone, visit = phone_of(config), state["visit"]
        if visit["do_not_call"]:
            return {"next": "human", "human_kind": "do_not_call", "outcome": "on_hold",
                    "reason": "Customer is on the do-not-call list, so we did not dial"}
        dials = state.get("dials", 0) + 1
        said = (f"Hello {visit['name']}, this is the repair service about your {visit['appliance']} visit "
                f"tomorrow, {SLOT_WORDS[visit['slot']]}. {MENU}")
        phone.say(said)
        key = phone.key()
        log = [{"agent": said}, {"customer_key": key}]

        def reply(text, result, **update):
            if text:
                phone.say(text)
                log.append({"agent": text})
            store.save_response(visit["id"], dials, key, result)
            return {"dials": dials, "transcript": log, **update}

        if key == "1":
            return reply("Thank you, your visit is confirmed.", "confirm", next="detail", outcome="confirmed",
                         reason="Customer pressed 1")
        if key == "2":
            return reply("Your visit is cancelled, free of charge. Goodbye.", "cancel", next="save",
                         outcome="cancelled", reason="Customer pressed 2")
        if key == "3":
            return reply("Sure, let us find a better time.", "reschedule", next="detail", wants_change=True,
                         outcome="on_hold", reason="Customer pressed 3")
        if key and rules.wants_no_calls(key):
            store.set_do_not_call(visit["customer_id"])
            return reply("Understood, we will not call you again. Goodbye.", "do_not_call", next="human",
                         human_kind="do_not_call", outcome="on_hold", reason="Customer asked not to be called")

        result = "wrong_key" if key else "no_answer"
        if dials < MAX_DIALS:
            return reply("Sorry, that is not a valid choice." if key else None, result, next="redial")
        return reply("Sorry, I could not understand. A colleague will contact you." if key else None, result,
                     next="human", human_kind="unclear" if key else "no_answer", outcome="on_hold",
                     reason=f"{'Wrong key' if key else 'No answer'} on {dials} attempts")

    # ---------- agent 2 ----------
    def detail_agent(state, config):
        phone, visit = phone_of(config), state["visit"]
        details = dict(state.get("details") or {})
        turns = state.get("turns", 0)
        if turns >= MAX_TURNS:
            text = "A colleague will call you to take the remaining required details. Thank you."
            phone.say(text)
            return {"next": "human", "human_kind": "unclear", "outcome": "on_hold", "transcript": [{"agent": text}],
                    "reason": f"Still unclear after {turns} questions: {missing(state, details)}"}

        said = state.get("prompt") or ask_for(state, details)
        phone.say(said)
        heard = phone.listen()
        out = {"turns": turns + 1, "prompt": "", "transcript": [{"agent": said}, {"customer": heard}]}

        def stop(text, **update):
            phone.say(text)
            out["transcript"].append({"agent": text})
            return {**out, **update}

        if heard is None:
            return {**out, "next": "detail"}

        # Danger and "do not call" are checked by plain rules, before and regardless of the model.
        if rules.is_danger(heard):
            return stop("Please switch the appliance off at the mains and do not use it. "
                        "A colleague will call you right away.",
                        next="human", human_kind="urgent", outcome="on_hold", details={**details, "problem": heard},
                        reason=f"Safety risk reported: \"{heard}\"")
        if rules.wants_no_calls(heard):
            store.set_do_not_call(visit["customer_id"])
            keep = state["outcome"] == "confirmed"
            return stop("Understood, we will not call you again. Goodbye.",
                        next="human", human_kind="do_not_call",
                        reason="Asked not to be called again" + (", but had confirmed the visit" if keep else ""))
        try:
            got = brain.extract(heard)
        except Exception as error:  # model down or invalid output: never leave the customer hanging
            return stop("Sorry, I have a technical problem. A colleague will contact you.",
                        next="human", human_kind="system_error", outcome="on_hold",
                        reason=f"Language model failed: {type(error).__name__}")

        for field in ("problem", "landmark"):
            if getattr(got, field):
                details[field] = getattr(got, field)
        time = read_time(got.time_words, visit["slot"], heard)
        if time in SLOTS:
            details["slot"] = time
        out["details"] = details

        if got.intent == "cancel":
            return stop("Your visit is cancelled, free of charge. Goodbye.", next="save", outcome="cancelled",
                        reason=f"Customer cancelled on the call: \"{heard}\"")
        if got.intent == "not_home":
            details.pop("slot", None)
            return {**out, "next": "detail", "wants_change": True, "outcome": "on_hold",
                    "reason": f"Customer will not be home: \"{heard}\"",
                    "prompt": f"No problem. Would you like another time tomorrow ({open_times()}), or shall I cancel?"}
        if time == "other_day":
            return stop("I can only plan tomorrow. A colleague will call you to fix another day.",
                        next="human", human_kind="unclear", outcome="on_hold", reason="Customer wants another day")
        if got.intent == "question" and got.question:
            return {**out, "next": "faq", "question": got.question}
        if time == "vague":
            return {**out, "next": "detail", "wants_change": True, "outcome": "on_hold",
                    "reason": f"Time not clear: \"{heard}\"",
                    "prompt": f"Which time exactly? Free tomorrow: {open_times()}."}
        return {**out, "next": "detail" if missing({**state, **out}, details) else "slot"}

    def missing(state, details):
        need = ["problem", "landmark"] + (["slot"] if state.get("wants_change") else [])
        return ", ".join(f for f in need if not details.get(f))

    def ask_for(state, details):
        words = {"problem": "what is wrong with the appliance", "landmark": "a landmark near your home",
                 "slot": f"which time suits you ({open_times()})"}
        need = [words[f] for f in missing(state, details).split(", ")]
        text = f"Please tell me {', and '.join(need)}."
        if "slot" not in details and not state.get("wants_change"):
            text += " Tell me too if you prefer another time."
        return text

    def open_times():
        slots = list(dict.fromkeys(slot for slot, _ in store.free_slots()))
        return ", ".join(SLOT_WORDS[s] for s in slots) or "no other time is free"

    def check_slot(state, config):
        """Book the time in PostgreSQL while the customer is still on the line."""
        phone, visit, details = phone_of(config), state["visit"], dict(state["details"])
        wanted = details.setdefault("slot", visit["slot"])
        if not store.move_visit(visit["id"], wanted):
            details.pop("slot")
            return {"next": "detail", "details": details, "wants_change": True, "outcome": "on_hold",
                    "reason": f"Asked for {wanted}, which is full",
                    "prompt": f"Sorry, {SLOT_WORDS[wanted]} is full. Free tomorrow: {open_times()}. Which one suits you?"}
        moved = wanted != visit["slot"]
        text = f"Done. Our technician will come tomorrow, {SLOT_WORDS[wanted]}. Thank you."
        phone.say(text)
        return {"next": "save", "details": details, "transcript": [{"agent": text}],
                "outcome": "rescheduled" if moved else "confirmed",
                "reason": f"Customer moved from {visit['slot']} to {wanted}" if moved
                          else "Customer confirmed the booked time"}

    # ---------- RAG ----------
    def faq_agent(state, config):
        phone, visit, question = phone_of(config), state["visit"], state["question"]
        try:
            answer, sources = brain.answer(question)
        except Exception:
            answer, sources = None, []
        if answer:
            store.log_decision("faq_agent", visit["id"], "answered", f"\"{question}\" answered from {sources}")
        else:
            answer = "I do not have that answer, so I am passing your question to a colleague who will contact you."
            store.log_decision("faq_agent", visit["id"], "question passed on", f"Not in the FAQ: \"{question}\"",
                               human="question")
        phone.say(answer)
        done = not missing(state, state.get("details") or {})
        return {"next": "slot" if done else "detail", "question": None, "transcript": [{"agent": answer}]}

    # ---------- endings ----------
    def human_handoff(state):
        store.log_decision("human_handoff", state["visit"]["id"], state["outcome"], state["reason"],
                           human=state["human_kind"])
        return {}

    def save_call(state):
        visit_id, outcome, reason = state["visit"]["id"], state["outcome"], state["reason"]
        store.set_visit_status(visit_id, outcome)
        if outcome == "cancelled":
            store.release_slot(visit_id)
        store.save_call({"visit_id": visit_id, "customer": state["visit"]["name"], "outcome": outcome,
                         "reason": reason, "human_kind": state.get("human_kind"),
                         "extracted": state.get("details") or {}, "transcript": state.get("transcript", [])})
        return {}

    g = StateGraph(CallState)
    for node in (calling_agent, detail_agent, check_slot, faq_agent, human_handoff, save_call):
        g.add_node(node.__name__, node)
    go = {"redial": "calling_agent", "detail": "detail_agent", "faq": "faq_agent", "slot": "check_slot",
          "human": "human_handoff", "save": "save_call"}

    def route(*allowed):
        return (lambda state: state["next"]), {name: go[name] for name in allowed}

    g.add_edge(START, "calling_agent")
    g.add_conditional_edges("calling_agent", *route("redial", "detail", "human", "save"))
    g.add_conditional_edges("detail_agent", *route("detail", "faq", "slot", "human", "save"))
    g.add_conditional_edges("faq_agent", *route("detail", "slot"))
    g.add_conditional_edges("check_slot", *route("detail", "save"))
    g.add_edge("human_handoff", "save_call")
    g.add_edge("save_call", END)
    return g.compile()


class DayState(TypedDict, total=False):
    queue: list
    results: Annotated[list, operator.add]
    decisions: list


def build_day_graph(store, brain, phone_for):
    """phone_for(visit) returns the phone line to use for that visit."""
    call = build_call_graph(store, brain)

    def make_call(state):
        visit, *rest = state["queue"]
        print(f"\nCall to {visit['name']} ({visit['id']}, {visit['slot']})")
        end = call.invoke({"visit": visit}, {"configurable": {"phone": phone_for(visit)},
                                             "run_name": f"call {visit['id']}", "metadata": {"visit": visit["id"]}})
        print(f"  Result:   {end['outcome']} - {end['reason']}")
        return {"queue": rest, "results": [{"visit": visit["id"], "outcome": end["outcome"], "reason": end["reason"]}]}

    def decision_agent(state):
        return {"decisions": build_schedule(store, state["results"])}

    g = StateGraph(DayState)
    g.add_node("make_call", make_call)
    g.add_node("decision_agent", decision_agent)
    g.add_edge(START, "make_call")
    g.add_conditional_edges("make_call", lambda s: "make_call" if s["queue"] else "decision_agent",
                            ["make_call", "decision_agent"])
    g.add_edge("decision_agent", END)
    return g.compile()
