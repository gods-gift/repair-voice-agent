# Results for the 8 test cases

| case | customer does | visit | visit status | slot | human | why | as expected |
|---|---|---|---|---|---|---|---|
| 1 | Presses 7 | V2 | confirmed | 09-11 | no | Customer confirmed the booked time | yes |
| 2 | Does not answer | V3 | on_hold | 09-11 | yes | No answer on 2 attempts | yes |
| 3 | Presses 1, then says "Actually, I will not be home" | V4 | cancelled | freed | no | Customer cancelled on the call: "Please cancel the visit" | yes |
| 4 | Says "Come sometime after lunch, maybe" | V5 | on_hold | 11-13 | yes | Still unclear after 4 questions: slot | yes |
| 5 | Asks for a slot that is already full | V6 | rescheduled | 16-18 | no | Customer moved from 14-16 to 16-18 | yes |
| 6 | Reports a burning smell from the appliance | V7 | on_hold | 11-13 | yes | Safety risk reported: "There is a burning smell coming from the microwave" | yes |
| 7 | Asks "How much will the repair cost?" | V8 | confirmed | 14-16 | yes | Customer confirmed the booked time | yes |
| 8 | Says "Do not call me again" | V9 | confirmed | 16-18 | yes | Asked not to be called again, but had confirmed the visit | yes |
| extra | Confirms, asks a question the FAQ can answer | V1 | confirmed | 09-11 | no | Customer confirmed the booked time | yes |
| extra | Presses 2 to cancel | V10 | cancelled | freed | no | Customer pressed 2 | yes |
