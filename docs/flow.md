# Flow diagram

```mermaid
flowchart TD
    A([Tomorrow's 10 visits]) --> C[1 Calling agent<br/>Press 1, 2 or 3]
    C -->|no answer or wrong key, first time| C
    C -->|1 confirm or 3 reschedule| D[2 Detail agent<br/>problem, landmark, time]
    C -->|2 cancel| S[Save call]
    C -->|second failure or do not call| H[Human handoff]
    D -->|something missing or unclear| D
    D -->|customer asks a question| F[FAQ agent, RAG]
    F -->|answered, or passed to a human| D
    F -->|nothing left to ask| B
    D -->|all details known| B[Check slot in PostgreSQL]
    B -->|slot is full, offer free times| D
    B -->|booked| S
    D -->|danger, do not call, still unclear, model failed| H
    D -->|cancels while talking| S
    H --> S
    S -->|next visit| C
    S -->|all calls done| E[3 Decision agent<br/>final schedule and waiting list]
    E --> P[(PostgreSQL<br/>schedule)]
    E --> M[(MongoDB<br/>decision log)]
```
