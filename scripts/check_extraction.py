"""How good is the base model at turning replies into JSON?

data/test_replies.jsonl has 20 "tuning" replies, used while improving the prompt and the
time rules, and 10 "held out" replies that were written before the final version was run.
None of them is in the prompt. intent and time must match exactly. For problem and landmark
we check only that they are filled when said and empty when not, because the wording is free."""
import json
import sys
from collections import Counter

from agent.config import ROOT
from agent.llm import Brain
from agent.times import read_time

sys.stdout.reconfigure(encoding="utf-8")


def main():
    brain, total, right, fields = Brain(), Counter(), Counter(), Counter()
    for line in (ROOT / "data/test_replies.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        got = brain.extract(row["text"]).model_dump()
        got["time"] = read_time(got["time_words"], booked="09-11", heard=row["text"])
        want, group = row["want"], row["group"]
        wrong = [f for f in ("intent", "time") if got[f] != want[f]]
        wrong += [f for f in ("problem", "landmark") if bool(got[f]) != want[f]]
        total[group] += 1
        right[group] += not wrong
        fields[group] += 4 - len(wrong)
        print(f"{'WRONG ' + ', '.join(wrong) if wrong else 'ok'} | {group} | {row['text']}\n    {json.dumps(got, ensure_ascii=False)}")
    for g in total:
        print(f"{g}: {right[g]} of {total[g]} replies fully correct, {fields[g]} of {4 * total[g]} fields correct")


if __name__ == "__main__":
    main()
