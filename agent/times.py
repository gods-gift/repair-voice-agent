"""Turn the customer's own time words into a slot.

The small model sometimes read "10 am" as 14-16, so it now only copies the words and
this code decides. If the words are not clear, the answer is "vague" and the agent asks again."""
import re

from .config import SLOTS

OTHER_DAY = re.compile(r"next week|day after|another day|some other day|other day|(mon|tues|wednes|thurs|fri|satur|sun)day|"
                       r"\bpars[ou]n?\b|agle|परसों|परसो|अगले|(सोम|मंगल|बुध|गुरु|शुक्र|शनि|रवि)वार", re.I)
VAGUE = re.compile(r"maybe|perhaps|some ?time|any ?time|not sure|\bor\b|guess|whenever|\bya\b|shayad|kabhi|"
                   r"शायद|कभी|\sया\s|पक्का नहीं", re.I)
SAME = re.compile(r"same|that time|booked time|this time|(time|samay) (is |bhi )?(fine|ok|okay|good|works|theek|thik)|wahi|usi|"
                  r"वही|उसी|(समय|टाइम) (भी )?(ठीक|सही)", re.I)
NUMBERS = {"nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "noon": 12, "two": 2, "three": 3, "four": 4, "five": 5,
           "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5,
           "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "teen": 3, "char": 4, "paanch": 5}
WORD = re.compile(r"(?<!\w)(" + "|".join(NUMBERS) + r")(?!\w)", re.I)


def read_time(words, booked, heard):
    """Return a slot, or 'not_said', 'other_day' or 'vague'. `heard` is the full reply."""
    if not words:
        return "not_said"
    if words.lower().strip(" .") not in heard.lower():
        return "vague"  # the model changed the words instead of copying them, so ask again
    if OTHER_DAY.search(words):
        return "other_day"
    if VAGUE.search(words):
        return "vague"
    if SAME.search(words):
        return booked
    number = re.search(r"\d{1,2}", words)  # also matches Hindi digits; int() reads them
    word = WORD.search(words)
    if not number and not word:
        return "vague"
    hour = int(number.group()) if number else NUMBERS[word.group().lower()]
    if hour < 8:
        hour += 12  # we work 9 am to 6 pm, so 3 means 3 pm
    return next((s for s in SLOTS if int(s[:2]) <= hour < int(s[3:])), "vague")
