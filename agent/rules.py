"""Plain keyword rules for the two things we never leave to a language model:
danger, and a request not to be called."""
import re

DANGER = re.compile(
    r"burn(ing|t)|smoke|spark|\bfire\b(?! (station|brigade))|electric shock|gas leak|"
    r"जल(ने|ना|ी| रह)|जला(?!राम)|धुआ|धुंआ|चिंगारी|आग(?!े|रा)|करंट|गैस लीक|"
    r"jalne|jal rah|dhua|chingari|\baag\b|current lag", re.I)

# "Don't call before 10" is a normal request, so the sentence must end after "call me again".
STOP_CALLING = re.compile(
    r"(never|stop) call|(do not|don'?t) call( me| us)?( again| any ?more| ever)*\W*$|remove my number|"
    r"(फोन|फ़ोन|कॉल) (मत|न|ना|नहीं) कर|(phone|call) (mat|na|nahi) kar", re.I)


def is_danger(text):
    return bool(DANGER.search(text or ""))


def wants_no_calls(text):
    return bool(STOP_CALLING.search(text or ""))
