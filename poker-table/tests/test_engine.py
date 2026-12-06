import random

import pytest

from table.cards import best_hand
from table.engine import Hand, IllegalAction


def cat(cards):
    return best_hand(cards.split())[2]


def test_categories():
    assert cat("As Ks Qs Js Ts 2d 3c") == 8
    assert cat("9h 9d 9s 9c 2d 3c 4h") == 7
    assert cat("9h 9d 9s 2c 2d 3c 4h") == 6
    assert cat("2h 7h 9h Jh Kh 3c 4d") == 5
    assert cat("Ah 2d 3c 4s 5h 9c Kd") == 4  # wheel
    assert cat("9h 9d 9s 2c 5d 7c Kh") == 3
    assert cat("9h 9d 2s 2c 5d 7c Kh") == 2
    assert cat("9h 9d 3s 2c 5d 7c Kh") == 1
    assert cat("9h Td 3s 2c 5d 7c Kh") == 0


def test_kicker_and_wheel_order():
    assert best_hand("Ah Ad Kc 7s 2d".split())[0] > best_hand("Ah Ad Qc 7s 2d".split())[0]
    assert best_hand("2h 3d 4c 5s 6d".split())[0] > best_hand("Ah 2d 3c 4s 5d".split())[0]


def scripted(actions):
    """decide() that plays a fixed list of (seat, action) and checks the seat order."""
    it = iter(actions)

    def decide(seat, v):
        want_seat, a = next(it)
        assert seat == want_seat, (seat, want_seat, v["street"])
        return dict(a)
    return decide


def test_preflop_order_and_fold_win():
    h = Hand([200] * 4, button=0, seed=1)
    # seat 1 small blind, seat 2 big blind, seat 3 acts first preflop
    r = h.play(scripted([(3, {"type": "fold"}), (0, {"type": "fold"}), (1, {"type": "fold"})]))
    assert r["won"] == [0, 0, 3, 0] and r["net"] == [0, -1, 1, 0] and not r["showdown"]


def test_big_blind_option_and_postflop_order():
    h = Hand([200] * 4, button=0, seed=2)
    acts = [(3, {"type": "call"}), (0, {"type": "call"}), (1, {"type": "call"}), (2, {"type": "check"})]
    acts += [(s, {"type": "check"}) for s in (1, 2, 3, 0)] * 3   # flop, turn, river: small blind acts first
    r = h.play(scripted(acts))
    assert r["showdown"] and sum(r["won"]) == 8 and sum(r["net"]) == 0


def test_min_raise_enforced():
    h = Hand([200] * 4, button=0, seed=3)

    def decide(seat, v):
        assert v["legal"]["raise"] == (4, 200)
        return {"type": "raise", "to": 3}
    with pytest.raises(IllegalAction):
        h.play(decide)


def test_side_pot():
    # seat 3 has only 20 chips and goes all-in; seats 0 and 1 keep betting into a side pot
    h = Hand([200, 200, 200, 20], button=2, seed=4)   # seat 3 small blind, seat 0 big blind, seat 1 first
    acts = [(1, {"type": "raise", "to": 50}), (2, {"type": "fold"}), (3, {"type": "call"}), (0, {"type": "call"})]
    acts += [(0, {"type": "check"}), (1, {"type": "check"})] * 3
    r = h.play(scripted(acts))
    assert [p["amount"] for p in r["pots"]] == [60, 60]
    assert r["pots"][0]["eligible"] == [0, 1, 3] and r["pots"][1]["eligible"] == [0, 1]
    assert sum(r["won"]) == 120 and sum(r["net"]) == 0


def test_short_allin_does_not_reopen():
    # button 0: seat 1 SB, seat 2 BB, seat 3 opens to 10, seat 0 shoves 14 total (short raise of 4 < 8)
    h = Hand([200, 14, 200, 200], button=3, seed=5)    # seat 0 SB, seat 1 BB(14 stack), seat 2 first
    seen = {}

    def decide(seat, v):
        seen.setdefault(seat, []).append(v["legal"])
        if v["street"] != "preflop":
            return {"type": "check"} if v["legal"]["check"] else {"type": "call"}
        if seat == 2 and len(seen[2]) == 1:
            return {"type": "raise", "to": 10}
        if seat == 3:
            return {"type": "call"}
        if seat == 0:
            return {"type": "fold"}
        if seat == 1:
            return {"type": "raise", "to": 14}  # all-in, raise of 4 is less than the full raise of 8
        return {"type": "call"}
    h.play(decide)
    # seat 2 already acted when the short all-in came: it may call but not re-raise
    assert seen[2][1]["raise"] is None and seen[2][1]["call"] == 4


def test_chips_conserved_random_sessions():
    rng = random.Random(0)
    for n in range(300):
        stacks = [rng.randint(3, 400) for _ in range(4)]

        def decide(seat, v):
            lg = v["legal"]
            opts = []
            if lg["fold"]:
                opts.append({"type": "fold"})
            if lg["check"]:
                opts.append({"type": "check"})
            if lg["call"] is not None:
                opts += [{"type": "call"}] * 3
            if lg["raise"]:
                lo, hi = lg["raise"]
                opts += [{"type": "raise", "to": rng.randint(lo, hi)}, {"type": "raise", "to": lo}]
            return rng.choice(opts)
        h = Hand(stacks, button=n % 4, seed=n)
        r = h.play(decide)
        assert sum(r["stacks"]) == sum(stacks)
        assert sum(r["net"]) == 0 and all(s >= 0 for s in r["stacks"])
