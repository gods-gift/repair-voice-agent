# The calls

## V2: Presses 7

- **Agent:** Hello Suresh Patil, this is the repair service about your refrigerator visit tomorrow, 9 to 11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 7
- **Agent:** Sorry, that is not a valid choice.
- **Agent:** Hello Suresh Patil, this is the repair service about your refrigerator visit tomorrow, 9 to 11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 1
- **Agent:** Thank you, your visit is confirmed.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home. Tell me too if you prefer another time.
- **Customer:** फ्रिज ठंडा नहीं कर रहा है, हनुमान मंदिर के पास, सुबह 9 बजे ठीक है
- **Agent:** Done. Our technician will come tomorrow, 9 to 11 am. Thank you.

Extracted JSON: `{"problem": "Fridge is not cooling", "landmark": "near Hanuman Mandir", "slot": "09-11"}`

## V3: Does not answer

- **Agent:** Hello Imran Shaikh, this is the repair service about your AC visit tomorrow, 9 to 11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** no answer
- **Agent:** Hello Imran Shaikh, this is the repair service about your AC visit tomorrow, 9 to 11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** no answer

Extracted JSON: `{}`

## V4: Presses 1, then says "Actually, I will not be home"

- **Agent:** Hello Meera Nair, this is the repair service about your microwave visit tomorrow, 11 am to 1 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 1
- **Agent:** Thank you, your visit is confirmed.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home. Tell me too if you prefer another time.
- **Customer:** Actually, I will not be home
- **Agent:** No problem. Would you like another time tomorrow (2 to 4 pm, 4 to 6 pm), or shall I cancel?
- **Customer:** Please cancel the visit
- **Agent:** Your visit is cancelled, free of charge. Goodbye.

Extracted JSON: `{}`

## V5: Says "Come sometime after lunch, maybe"

- **Agent:** Hello Karan Mehta, this is the repair service about your geyser visit tomorrow, 11 am to 1 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 3
- **Agent:** Sure, let us find a better time.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home, and which time suits you (11 am to 1 pm, 2 to 4 pm, 4 to 6 pm).
- **Customer:** Come sometime after lunch, maybe
- **Agent:** No problem. Would you like another time tomorrow (11 am to 1 pm, 2 to 4 pm, 4 to 6 pm), or shall I cancel?
- **Customer:** The geyser is not heating, I live opposite the post office
- **Agent:** Please tell me which time suits you (11 am to 1 pm, 2 to 4 pm, 4 to 6 pm).
- **Customer:** I am not sure about the time
- **Agent:** No problem. Would you like another time tomorrow (11 am to 1 pm, 2 to 4 pm, 4 to 6 pm), or shall I cancel?
- **Customer:** Not sure, you decide
- **Agent:** A colleague will call you to take the remaining required details. Thank you.

Extracted JSON: `{"problem": "Geysir is not heating", "landmark": "opposite the post office"}`

## V6: Asks for a slot that is already full

- **Agent:** Hello Fatima Khan, this is the repair service about your water purifier visit tomorrow, 2 to 4 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 3
- **Agent:** Sure, let us find a better time.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home, and which time suits you (11 am to 1 pm, 2 to 4 pm, 4 to 6 pm).
- **Customer:** The purifier is leaking. Landmark is Shivaji Park gate 2. Please come at 9 in the morning.
- **Agent:** Sorry, 9 to 11 am is full. Free tomorrow: 11 am to 1 pm, 2 to 4 pm, 4 to 6 pm. Which one suits you?
- **Customer:** Okay, 4 pm to 6 pm works
- **Agent:** Done. Our technician will come tomorrow, 4 to 6 pm. Thank you.

Extracted JSON: `{"problem": "Purifier is leaking", "landmark": "Shivaji Park gate 2", "slot": "16-18"}`

## V7: Reports a burning smell from the appliance

- **Agent:** Hello George Thomas, this is the repair service about your microwave visit tomorrow, 11 am to 1 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 1
- **Agent:** Thank you, your visit is confirmed.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home. Tell me too if you prefer another time.
- **Customer:** There is a burning smell coming from the microwave
- **Agent:** Please switch the appliance off at the mains and do not use it. A colleague will call you right away.

Extracted JSON: `{"problem": "There is a burning smell coming from the microwave"}`

## V8: Asks "How much will the repair cost?"

- **Agent:** Hello Pooja Verma, this is the repair service about your AC visit tomorrow, 2 to 4 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 1
- **Agent:** Thank you, your visit is confirmed.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home. Tell me too if you prefer another time.
- **Customer:** How much will the repair cost?
- **Agent:** I do not have that answer, so I am passing your question to a colleague who will contact you.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home. Tell me too if you prefer another time.
- **Customer:** AC is not cooling, near Rajiv Chowk metro station, 2 pm is fine
- **Agent:** Done. Our technician will come tomorrow, 2 to 4 pm. Thank you.

Extracted JSON: `{"problem": "AC is not cooling", "landmark": "near Rajiv Chowk metro station", "slot": "14-16"}`

## V9: Says "Do not call me again"

- **Agent:** Hello Vikram Singh, this is the repair service about your refrigerator visit tomorrow, 4 to 6 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 1
- **Agent:** Thank you, your visit is confirmed.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home. Tell me too if you prefer another time.
- **Customer:** Do not call me again
- **Agent:** Understood, we will not call you again. Goodbye.

Extracted JSON: `{}`

## V1: Confirms, asks a question the FAQ can answer

- **Agent:** Hello Anita Rao, this is the repair service about your washing machine visit tomorrow, 9 to 11 am. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 1
- **Agent:** Thank you, your visit is confirmed.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home. Tell me too if you prefer another time.
- **Customer:** What is the visit charge?
- **Agent:** The visit and inspection charge is 299 rupees.
- **Agent:** Please tell me what is wrong with the appliance, and a landmark near your home. Tell me too if you prefer another time.
- **Customer:** The washing machine is not draining water. Landmark is near City Mall. The same time is fine.
- **Agent:** Done. Our technician will come tomorrow, 9 to 11 am. Thank you.

Extracted JSON: `{"problem": "Washing machine is not draining water", "landmark": "near City Mall", "slot": "09-11"}`

## V10: Presses 2 to cancel

- **Agent:** Hello Lakshmi Iyer, this is the repair service about your washing machine visit tomorrow, 4 to 6 pm. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** pressed 2
- **Agent:** Your visit is cancelled, free of charge. Goodbye.

Extracted JSON: `{}`
