"""Make the two LangSmith traces: one call that works and one where the model fails.

Needs LANGSMITH_TRACING=true and LANGSMITH_API_KEY in .env.
python -m scripts.make_traces           make the traces
python -m scripts.make_traces --share   also create public links (anyone with a link can read them)"""
import os
import sys
import uuid

from langchain_core.tracers.langchain import wait_for_all_tracers

from agent.graph import build_call_graph
from agent.llm import Brain
from agent.phone import ScriptedPhone
from agent.store import Store

sys.stdout.reconfigure(encoding="utf-8")


def main():
    traced = os.getenv("LANGSMITH_TRACING", "").lower() == "true" and os.getenv("LANGSMITH_API_KEY")
    if not traced:
        print("LangSmith is not set up in .env, so this run is not traced.\n")
    store = Store()
    runs = {
        "successful call": ("V1", Brain(), ["What is the visit charge?",
                                           "Washing machine is not draining, near City Mall, same time is fine"]),
        # A model name that does not exist: the model step fails and the call goes to a human.
        "failed model call": ("V8", Brain(model="model-that-is-down"), ["AC is not cooling, near the metro station"]),
    }
    ids = {}
    for name, (visit_id, brain, says) in runs.items():
        store.reset()
        visit = next(v for v in store.visits() if v["id"] == visit_id)
        ids[name] = uuid.uuid4()
        print(f"{name}:")
        end = build_call_graph(store, brain).invoke(
            {"visit": visit}, {"configurable": {"phone": ScriptedPhone(["1"], says)}, "run_id": ids[name], "run_name": name})
        print(f"  Result:   {end['outcome']} - {end['reason']}\n")
    if traced:
        wait_for_all_tracers()
        from langsmith import Client
        for name, run_id in ids.items():
            print(name, Client().share_run(run_id) if "--share" in sys.argv else run_id)


if __name__ == "__main__":
    main()
