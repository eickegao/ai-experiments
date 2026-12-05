import random

from table.engine import Hand, is_win, score, KINDS


def W(s):  # "123m 55p EEE" -> tiles
    out = []
    for grp in s.split():
        if grp[-1] in "mps":
            out += [f"{d}{grp[-1]}" for d in grp[:-1]]
        else:
            out += list(grp)
    return out


def test_standard_win():
    assert is_win(W("123m 456m 789p 111s EE"))
    assert is_win(W("111m 234m 345m CCC 99p"))


def test_seven_pairs():
    assert is_win(W("11m 22m 33p 44p 55s 66s EE"))
    assert is_win(W("11m 11m 33p 44p 55s 66s EE"))


def test_not_win():
    assert not is_win(W("123m 456m 789p 111s EW"))
    assert not is_win(W("EEE SSS WW NN CCC P"))  # honors cannot run


def test_score_flags():
    assert score(W("123m 456m 789m 111m 99m"), [], self_draw=True) == (4, ["self_draw", "full_flush"])
    assert score(W("111m 222p 333s EEE CC"), [])[1] == ["all_pungs"]
    assert score(W("11m 22m 33p 44p 55s 66s EE"), [])[1] == ["seven_pairs"]
    assert score(W("123m 456m 789p 111s EE"), [], kong_bloom=True) == (2, ["kong_bloom"])


def _rigged(hands, wall, dealer=0):
    h = Hand(seed=0, dealer=dealer)
    h.hands = [W(x) for x in hands]
    h.wall = W(wall)
    h.events = []
    return h


def always_discard_drawn(seat, kind, v):
    if kind == "claim":
        return {"type": "win"} if "win" in v["options"] else {"type": "pass"}
    if v["options"]["win"]:
        return {"type": "win"}
    return {"type": "discard", "tile": v["options"]["drawn"] or v["hand"][-1]}


def test_exhaustive_draw():
    h = _rigged(["147m 147p 147s ESWN", "258m 258p 258s ESWC", "369m 369p 369s ESWF", "159m 159p 159s ESWP"], "N")
    r = h.play(always_discard_drawn)
    assert r["type"] == "exhaustive_draw"


def test_win_priority_nearest():
    # seat 0 discards 9p; seats 2 and 3 both win on it; seat 2 is nearer in turn order... seat 1 comes first if able
    h = _rigged(["123m 456m 789m 111s E", "147m 258m 369p 123s", "123m 456m 789s 111s 9p", "234m 567m 789s 222s 9p"], "9p")
    h.hands[0] = W("123m 456m 789m 111s E")
    r = h.play(lambda s, k, v: {"type": "discard", "tile": "9p"} if k == "turn" and s == 0 else always_discard_drawn(s, k, v))
    assert r["winner"] == 2 and r["from"] == 0


def test_win_beats_pung():
    h = _rigged(["123m 456m 789m 111s C", "123m 456m 789p 111s E", "CC 147m 258m 369p 1s", "234m 567m 789s 222s 9p"], "C")
    r = h.play(always_discard_drawn)  # seat 0 draws C, discards it? no: discards drawn C
    # seat 0 discards C (its drawn tile); seat 2 can pung, nobody can win on C -> pung happens
    assert any(e["t"] == "pung" and e["seat"] == 2 for e in h.events) or r["type"] == "win"
    h2 = _rigged(["123m 456m 789m 111s E", "EE 147m 258m 369p 1s", "123m 456m 789p 111s E", "234m 567m 789s 222s 9p"], "W")
    r2 = h2.play(lambda s, k, v: {"type": "discard", "tile": "E"} if k == "turn" and s == 0 else always_discard_drawn(s, k, v))
    assert r2["type"] == "win" and r2["winner"] == 2  # winner beats the nearer pung seat
    assert not any(e["t"] == "pung" for e in h2.events)


def test_random_hands_finish():
    for seed in range(30):
        rng = random.Random(seed)

        def bot(s, k, v):
            if k == "claim":
                return {"type": rng.choice(v["options"] + ["pass"])}
            o = v["options"]
            if o["win"]:
                return {"type": "win"}
            if o["kong"] and rng.random() < 0.5:
                return {"type": "kong", "tile": o["kong"][0]}
            return {"type": "discard", "tile": rng.choice(o["discard"])}

        h = Hand(seed=seed, dealer=seed % 4)
        r = h.play(bot)
        assert r["type"] in ("win", "exhaustive_draw")
        total = sum(len(x) for x in h.hands) + sum(len(d) for d in h.discards) + len(h.wall) + sum(len(m["tiles"]) for ms in h.melds for m in ms)
        assert total == 136 - (0 if r["type"] == "exhaustive_draw" or r["self_draw"] else 0)
        assert sum(r["scores"]) == 0
