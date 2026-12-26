"""You play the customer: python -m scripts.call_me V1

Resets the mock data first. Press Enter for no answer or silence."""
import sys

from agent.graph import build_call_graph
from agent.llm import Brain
from agent.phone import ConsolePhone
from agent.store import Store

sys.stdout.reconfigure(encoding="utf-8")
sys.stdin.reconfigure(encoding="utf-8")

store = Store()
store.reset()
visit = next(v for v in store.visits() if v["id"] == (sys.argv[1] if len(sys.argv) > 1 else "V1"))
end = build_call_graph(store, Brain()).invoke({"visit": visit}, {"configurable": {"phone": ConsolePhone()}})
print(f"\nResult: {end['outcome']} - {end['reason']}\nDetails: {end.get('details')}")
