# Integration design

How the agent would plug into an existing booking platform. This is a design, not code.

```mermaid
flowchart LR
    subgraph BP[Existing booking platform]
        API[Booking API]
        UI[Staff screen]
    end
    subgraph VA[Voice agent service]
        W[Webhook receiver] --> Q[(Job queue)] --> G[LangGraph agents]
        G --> O[(Outbox table)]
    end
    T[Telephony provider<br/>Twilio or Exotel]
    API -->|visit.created, visit.changed| W
    G -->|start call| T
    T -->|key pressed, speech, call ended| W
    O -->|update visit, create human case| API
    API --> UI
    G --- PG[(PostgreSQL)]
    G --- MG[(MongoDB)]
```

**APIs we call on the platform**

| Call | Use |
|---|---|
| `GET /visits?date=` | Load tomorrow's visits at 5 pm |
| `PATCH /visits/{id}` | Confirm, move or cancel. Sends the version we read, so a newer staff edit is never overwritten |
| `POST /human-cases` | Show urgent and unclear cases on the staff screen |

**Webhooks we receive**

| Event | From | Action |
|---|---|---|
| `visit.created`, `visit.changed` | Platform | Add or update the call job |
| `call.key`, `call.speech` | Telephony | Continue the graph for that call |
| `call.ended` | Telephony | Save the result, or plan a second attempt |

Every webhook is checked by its signature, stored with its event ID and answered at once. The work happens in the queue.

**Database tables**

- The platform stays the owner of customers and visits. We keep a copy with its `external_id` and `version`.
- We own `call_responses` and `schedule` (PostgreSQL), and `calls` and `decisions` (MongoDB).
- New tables: `webhook_events` (event ID is unique), `outbox` (updates not yet sent) and `call_jobs` (state and attempts).

**Failure handling**

| Failure | What happens |
|---|---|
| Same webhook arrives twice | The unique event ID makes the second one do nothing |
| Platform API is down | The update waits in `outbox` and is retried with growing delays; after 5 tries staff are alerted |
| Call drops halfway | The LangGraph checkpoint is saved, so a second call continues with the known details |
| No answer | One more attempt, then a human case. The slot is held |
| Language model fails or is slow | One retry, then the customer is told a colleague will contact them |
| Two customers want the last slot | The unique constraint accepts one, and the other is offered free times |
| Danger reported | A human case is created at once, outside the normal queue |

**Before real calls:** dial only at allowed hours, check the do-not-call list before every dial, and hide phone numbers in logs and traces.
