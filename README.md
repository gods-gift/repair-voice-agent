# Voice AI agent for repair visits

It calls each customer booked for tomorrow, confirms the visit, collects the details and builds the technician schedule. Calls are simulated as text, with mock data only.

- [Flow diagram](docs/flow.md)
- [Integration design](docs/integration.md)
- [Results for the 8 test cases](results/test_cases.md), [all calls](results/calls.md) and [the schedule](results/schedule.md)
- [10 fine-tuning samples](data/finetune_samples.jsonl)
- LangSmith traces: [a successful call](https://aws.smith.langchain.com/public/bd357a98-322f-4105-ad75-f8747ef4fdcc/r) and [a failed model call](https://aws.smith.langchain.com/public/4f0c81dc-7807-4a9a-a5fe-ad5c1479fc00/r), where the call goes to a human

## Set up

You need Python 3.12, Docker and [Ollama](https://ollama.com). Everything runs on your computer and no paid API is used.

```
ollama pull qwen2.5:3b
docker compose up -d
pip install -r requirements.txt
cp .env.example .env
python run_demo.py
```

| Command | What it does |
|---|---|
| `python run_demo.py` | 10 calls, the schedule and the test case results |
| `python -m scripts.call_me V1` | You play the customer |
| `python -m pytest` | Tests that do not need the model |
| `python -m scripts.check_extraction` | Measures how well the model reads replies |
| `python -m scripts.make_traces --share` | The two LangSmith traces (needs a key in `.env`; if your account is outside the default US region, set `LANGSMITH_ENDPOINT` too) |

No Docker? `python -m scripts.local_db start` runs both databases from a conda folder. Create it with `conda create -p .env_local -c conda-forge python=3.12 postgresql=17 mongodb`.

## How it works

| Part | File | Job |
|---|---|---|
| Calling agent | `agent/graph.py` | Menu 1, 2, 3. Two attempts for no answer or a wrong key |
| Detail agent | `agent/graph.py`, `agent/llm.py` | Turns Hindi or English replies into JSON and asks only for what is missing |
| FAQ (RAG) | `agent/llm.py` | Finds the 3 closest FAQ entries. The model answers from them or says it does not know |
| Decision agent | `agent/decide.py` | Final schedule, waiting list and a reason for each choice |
| Human handoff | `agent/graph.py` | Saves the case with a priority |

**The model understands language. Code makes the decisions that must be right.**

- **Danger and "do not call":** keyword rules check these before the model, so they work even if the model is down.
- **Time:** the model only copies the customer's time words and `agent/times.py` turns them into a slot. An earlier version let the model choose, and it read "10 am" as 2 to 4 pm.
- **Schedule:** plain rules, so the result is repeatable and each reason is the real one.

**Choices I made where the task was open**

- **No answer twice:** the slot is held and a human calls. It is not given away, because the customer has not cancelled.
- **"Do not call me again" after pressing 1:** the visit stays, no more automated calls are made, and a human is told.
- **Unknown question:** it goes to a human, and the visit can still be confirmed.
- **Waiting list:** longest wait first, and only at the time they wanted. Dangerous problems go to a human.

## Why two databases

- **PostgreSQL** holds customers, visits, technicians, the waiting list, call responses and the schedule. These are linked facts with strict rules, and a wrong value sends a technician to the wrong home.
- **MongoDB** holds transcripts, extracted JSON and decision logs. Each call has a different length and different fields, and it is saved once and read as a whole.

**No double booking:** `UNIQUE (visit_date, technician_id, slot)` in [schema.sql](db/schema.sql). The code tries to write and PostgreSQL decides, so two calls at the same moment cannot take the same place. A test runs this race 20 times.

Queries: [schedule by technician](db/queries.sql) and [cases sent to a human](db/queries.mongodb.js).

## How well the model reads replies

`qwen2.5:3b` on `data/test_replies.jsonl`:

| Replies | Fully correct | Correct fields |
|---|---|---|
| 20 used while tuning the prompt and time rules | 13 | 70 of 80 |
| 10 held out | 9 | 39 of 40 |

No reply in either set was given a wrong time slot.

The held-out replies were written before the final version was run. Ten replies is a small test. Most mistakes make the agent ask again or pass the call to a human. The model sometimes words the problem wrongly, so the full transcript is always saved.

## Limits

- Calls are text only. `agent/phone.py` is the one place to connect telephony and speech.
- A waiting-list customer gets status `offered`. Calling them to confirm the new time is not built.
- A spoken cancellation is accepted without asking "are you sure?".
- The keyword rules cover common Hindi and English phrases, not every way to say them.
- Tomorrow is always treated as a working day.
