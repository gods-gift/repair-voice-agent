# Tomorrow's schedule

From `db/queries.sql`:

| technician | slot | customer | status | reason |
|---|---|---|---|---|
| Joseph | 09-11 | Imran Shaikh | held | No answer on 2 attempts |
| Joseph | 11-13 | George Thomas | held | Safety risk reported: "There is a burning smell coming from the microwave" |
| Joseph | 16-18 | Fatima Khan | confirmed | Customer moved from 14-16 to 16-18 |
| Ravi | 09-11 | Anita Rao | confirmed | Customer confirmed the booked time |
| Ravi | 11-13 | Rohit Das | offered | Waiting since 23 Dec, matches the wanted time |
| Ravi | 14-16 | Arjun Reddy | offered | Waiting since 25 Dec, any time is fine |
| Ravi | 16-18 | Vikram Singh | confirmed | Asked not to be called again, but had confirmed the visit |
| Salma | 09-11 | Suresh Patil | confirmed | Customer confirmed the booked time |
| Salma | 11-13 | Karan Mehta | held | Still unclear after 4 questions: slot |
| Salma | 14-16 | Pooja Verma | confirmed | Customer confirmed the booked time |

# Decisions

| subject | decision | reason |
|---|---|---|
| V1 | keep on schedule | Customer confirmed the booked time |
| V2 | keep on schedule | Customer confirmed the booked time |
| V3 | slot held for human | No answer on 2 attempts |
| V4 | slot freed | Customer cancelled on the call: "Please cancel the visit" |
| V5 | slot held for human | Still unclear after 4 questions: slot |
| V6 | keep on schedule | Customer moved from 14-16 to 16-18 |
| V7 | slot held for human | Safety risk reported: "There is a burning smell coming from the microwave" |
| V8 | keep on schedule | Customer confirmed the booked time |
| V9 | keep on schedule | Asked not to be called again, but had confirmed the visit |
| V10 | slot freed | Customer pressed 2 |
| W1 | offered 11-13 with T1 | Waiting since 23 Dec, matches the wanted time |
| W2 | sent to human | Safety risk: "Sparks when switched on" |
| W3 | offered 14-16 with T1 | Waiting since 25 Dec, any time is fine |
| W4 | stays on waiting list | No free slot at 09-11 |

# Sent to a human

From `db/queries.mongodb.js`:

| priority | kind | subject | reason |
|---|---|---|---|
| 1 | urgent | V7 | Safety risk reported: "There is a burning smell coming from the microwave" |
| 1 | urgent | W2 | Safety risk: "Sparks when switched on" |
| 2 | unclear | V5 | Still unclear after 4 questions: slot |
| 3 | no_answer | V3 | No answer on 2 attempts |
| 4 | do_not_call | V9 | Asked not to be called again, but had confirmed the visit |
| 5 | question | V8 | Not in the FAQ: "How much will the repair cost?" |
