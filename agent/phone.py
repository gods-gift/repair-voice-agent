"""The phone line. The graph only uses say(), key() and listen(), so a real
telephony provider could replace these classes without touching the agents."""


class ScriptedPhone:
    """Plays a mock customer from data/mock.json."""

    def __init__(self, keys, says):
        self.keys, self.says = list(keys), list(says)

    def say(self, text):
        print(f"  Agent:    {text}")

    def key(self):
        pressed = self.keys.pop(0) if self.keys else None
        print(f"  Customer: [{'no answer' if pressed is None else 'pressed ' + pressed}]")
        return pressed

    def listen(self):
        heard = self.says.pop(0) if self.says else None
        print(f"  Customer: {heard or '[silence]'}")
        return heard


class ConsolePhone:
    """You play the customer. Press Enter for no answer or silence."""

    def say(self, text):
        print(f"  Agent:    {text}")

    def key(self):
        return input("  Your key: ").strip() or None

    def listen(self):
        return input("  You say:  ").strip() or None
