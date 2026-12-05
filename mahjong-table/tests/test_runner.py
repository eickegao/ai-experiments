import json

from run_game import Table
from table.players import Reply


class Scripted:
    model, vendor = "scripted", "test"

    def __init__(self, texts):
        self.texts = list(texts)

    def chat(self, system, messages):
        return Reply(self.texts.pop(0), 0.0, {})


NAMES = ["Claude", "GPT", "Gemini", "DeepSeek"]
TURN_VIEW = {"seat": 0, "dealer": 0, "hand": ["1m", "2m", "5p"], "melds": [[], [], [], []], "discards": [[], [], [], []],
             "hand_sizes": [3, 13, 13, 13], "wall": 50, "scores": [0, 0, 0, 0],
             "options": {"win": False, "kong": [], "discard": ["1m", "2m", "5p"], "drawn": "5p"}}


def j(action, zh="嘴硬", en="Talk"):
    return json.dumps({"action": action, "say_zh": zh, "say_en": en, "think_zh": "想", "think_en": "think"})


def test_fallback_after_two_bad_replies():
    t = Table([Scripted(["nonsense", j("discard 9s")])] + [None] * 3, NAMES, [])
    a = t.decide(0, "turn", TURN_VIEW)
    assert a == {"type": "discard", "tile": "5p", "fallback": True}
    assert t.fallbacks == 1 and t.talk == []


def test_retry_then_ok():
    t = Table([Scripted(["nonsense", j("discard 1m")])] + [None] * 3, NAMES, [])
    assert t.decide(0, "turn", TURN_VIEW)["tile"] == "1m"
    assert t.talk == [{"who": "Claude", "action": "discard 1m", "zh": "嘴硬", "en": "Talk"}]


def test_pass_not_in_history():
    v = dict(TURN_VIEW, seat=2, options=["pung"], tile="5p", discarder=0)
    t = Table([None, None, Scripted([j("pass", "我有对子", "I had a pair")]), None], NAMES, [])
    assert t.decide(2, "claim", v)["type"] == "pass"
    assert t.talk == []
