"""No-limit Texas hold'em for four seats: one hand per `Hand`, the referee for every move.

Standard rules: small and big blind, preflop action starts left of the big blind, postflop left of the button; a raise must
be at least the size of the previous bet or raise in the street; an all-in for less than a full raise does not reopen the
betting for players who already acted; side pots; split pots with the odd chip going to the first winner left of the button.

`Hand.play(decide)` calls `decide(seat, view)` for every decision. `view` is the acting seat's view (own hole cards only)
plus `legal`: {"fold": bool, "check": bool, "call": int | None, "raise": (min_to, max_to) | None, "bet": bool}.
`decide` returns {"type": "fold" | "check" | "call" | "raise", "to": int (raise only), ...extra fields kept in the log}.
"""
from __future__ import annotations

import random

from .cards import best_hand, new_deck

STREETS = ["preflop", "flop", "turn", "river"]


class IllegalAction(ValueError):
    pass


class Hand:
    def __init__(self, stacks: list[int], button: int, sb: int = 1, bb: int = 2, seed: int = 0, hand_no: int = 1):
        self.n = len(stacks)
        assert self.n == 4, "this table is built for four seats"
        self.start_stacks = list(stacks)
        self.stacks = list(stacks)
        self.button, self.sb, self.bb, self.hand_no = button, sb, bb, hand_no
        self.deck = new_deck(random.Random(seed))
        self.holes: list[list[str]] = [[] for _ in range(self.n)]
        self.board: list[str] = []
        self.committed = [0] * self.n   # chips put in this hand
        self.bets = [0] * self.n        # chips put in this street
        self.folded = [False] * self.n
        self.allin = [False] * self.n
        self.street = "preflop"
        self.events: list[dict] = []
        self.history: list[dict] = []   # public action list for prompts

    # ---------- helpers ----------
    def pot(self) -> int:
        return sum(self.committed)

    def live(self) -> list[int]:
        return [i for i in range(self.n) if not self.folded[i]]

    def snap(self) -> dict:
        return {"stacks": list(self.stacks), "bets": list(self.bets), "pot": self.pot(), "board": list(self.board),
                "folded": list(self.folded), "allins": list(self.allin), "street": self.street}

    def log(self, ev: dict):
        ev.update(self.snap())
        self.events.append(ev)

    def put(self, seat: int, amount: int):
        amount = min(amount, self.stacks[seat])
        self.stacks[seat] -= amount
        self.bets[seat] += amount
        self.committed[seat] += amount
        if self.stacks[seat] == 0:
            self.allin[seat] = True
        return amount

    def seat_after(self, seat: int, k: int = 1) -> int:
        return (seat + k) % self.n

    # ---------- the hand ----------
    def play(self, decide) -> dict:
        sb_seat, bb_seat = self.seat_after(self.button), self.seat_after(self.button, 2)
        self.log({"t": "start", "hand_no": self.hand_no, "button": self.button, "sb_seat": sb_seat, "bb_seat": bb_seat})
        self.log({"t": "blind", "seat": sb_seat, "amount": self.put(sb_seat, self.sb), "kind": "small"})
        self.log({"t": "blind", "seat": bb_seat, "amount": self.put(bb_seat, self.bb), "kind": "big"})
        for _ in range(2):
            for k in range(1, self.n + 1):
                self.holes[self.seat_after(self.button, k)].append(self.deck.pop())
        self.log({"t": "deal", "holes": [list(h) for h in self.holes]})

        for street in STREETS:
            self.street = street
            if street != "preflop":
                self.deck.pop()  # burn
                self.board += [self.deck.pop() for _ in range(3 if street == "flop" else 1)]
                self.bets = [0] * self.n
                self.log({"t": "street"})
            first = self.seat_after(bb_seat) if street == "preflop" else self.seat_after(self.button)
            self.betting_round(first, decide, opening_bet=self.bb if street == "preflop" else 0)
            if len(self.live()) == 1:
                return self.finish(showdown=False)
        return self.finish(showdown=True)

    def legal(self, seat: int, current: int, last_raise: int, reraise_ok: bool) -> dict:
        to_call = current - self.bets[seat]
        stack = self.stacks[seat]
        max_to = self.bets[seat] + stack
        others_can_act = any(not self.folded[i] and not self.allin[i] for i in range(self.n) if i != seat)
        rz = None
        if reraise_ok and stack > to_call and others_can_act:
            min_to = current + max(last_raise, self.bb)
            rz = (min(min_to, max_to), max_to)
        return {"fold": to_call > 0, "check": to_call == 0, "call": min(to_call, stack) if to_call > 0 else None,
                "raise": rz, "bet": current == 0}

    def betting_round(self, first: int, decide, opening_bet: int):
        current = opening_bet if self.street == "preflop" else 0
        last_raise = self.bb
        can_act = lambda i: not self.folded[i] and not self.allin[i]
        needs = {i for i in range(self.n) if can_act(i)}
        if self.street == "preflop":
            current = max(self.bets)
        # nobody left to bet against: e.g. everyone but one player is all-in and that player has matched
        if len(needs) <= 1 and all(self.bets[i] >= current for i in needs):
            return
        reraise = set(needs)
        acted: set[int] = set()
        pos = first
        while needs:
            if pos in needs:
                lg = self.legal(pos, current, last_raise, pos in reraise)
                view = self.view(pos, lg, current)
                a = decide(pos, view)
                kind = self.apply(pos, a, lg)
                needs.discard(pos)
                acted.add(pos)
                if kind == "raise":
                    increment = self.bets[pos] - current
                    if increment >= last_raise:            # full raise: everybody may act and re-raise again
                        last_raise = increment
                        reraise = {i for i in range(self.n) if can_act(i)}
                        acted = {pos}
                    else:                                  # short all-in: no re-raise for those who already acted
                        reraise -= acted
                    current = self.bets[pos]
                    needs = {i for i in range(self.n) if can_act(i) and i != pos}
                if len(self.live()) == 1:
                    return
            pos = self.seat_after(pos)

    def apply(self, seat: int, a: dict, lg: dict) -> str:
        t = a.get("type")
        extra = {k: v for k, v in a.items() if k not in ("type", "to")}
        if t == "fold":
            if not lg["fold"]:
                raise IllegalAction("nothing to call: check instead of folding")
            self.folded[seat] = True
            amount = 0
        elif t == "check":
            if not lg["check"]:
                raise IllegalAction("you face a bet: call, raise or fold")
            amount = 0
        elif t == "call":
            if lg["call"] is None:
                raise IllegalAction("nothing to call")
            amount = self.put(seat, lg["call"])
        elif t == "raise":
            if not lg["raise"]:
                raise IllegalAction("raising is not allowed here")
            lo, hi = lg["raise"]
            to = int(a.get("to", 0))
            if not lo <= to <= hi:
                raise IllegalAction(f"raise must be to between {lo} and {hi}")
            amount = self.put(seat, to - self.bets[seat])
        else:
            raise IllegalAction(f"unknown action {t!r}")
        label = t
        if t == "raise":
            label = "bet" if lg["bet"] else "raise"
        rec = {"seat": seat, "street": self.street, "action": label, "amount": amount, "to": self.bets[seat],
               "allin": self.allin[seat]}
        self.history.append(rec)
        self.log({"t": "act", **rec, **extra})
        return t

    def view(self, seat: int, lg: dict, current: int) -> dict:
        return {"hand_no": self.hand_no, "seat": seat, "button": self.button, "street": self.street, "hole": list(self.holes[seat]),
                "board": list(self.board), "pot": self.pot(), "stacks": list(self.stacks), "bets": list(self.bets),
                "committed": list(self.committed), "folded": list(self.folded), "allin": list(self.allin),
                "current_bet": current, "to_call": current - self.bets[seat], "history": list(self.history), "legal": lg,
                "bb": self.bb}

    def finish(self, showdown: bool) -> dict:
        live = self.live()
        ranks = {}
        if showdown and len(live) > 1:
            while len(self.board) < 5:  # everyone all-in before the river: run the board out
                self.deck.pop()
                self.board += [self.deck.pop() for _ in range(3 if not self.board else 1)]
                self.street = STREETS[min(len(self.board) - 2, 3)]
                self.log({"t": "street", "runout": True})
            for i in live:
                score, five, cat = best_hand(self.holes[i] + self.board)
                ranks[i] = {"score": list(score), "five": five, "category": cat}
            self.log({"t": "showdown", "hands": {str(i): {"hole": self.holes[i], **ranks[i]} for i in live}})
        pots = self.split_pots(ranks)
        won = [0] * self.n
        for p in pots:
            for s, amt in p["shares"].items():
                won[s] += amt
        for i in range(self.n):
            self.stacks[i] += won[i]
        self.bets = [0] * self.n
        self.log({"t": "win", "pots": pots, "won": won})
        return {"hand_no": self.hand_no, "button": self.button, "showdown": bool(ranks), "board": self.board,
                "holes": self.holes, "pots": pots, "won": won, "committed": self.committed,
                "net": [self.stacks[i] - self.start_stacks[i] for i in range(self.n)], "stacks": list(self.stacks),
                "hands": {str(i): r for i, r in ranks.items()}}

    def split_pots(self, ranks: dict) -> list[dict]:
        levels = sorted({c for c in self.committed if c > 0})
        pots, prev = [], 0
        for lv in levels:
            amount = sum(min(c, lv) - min(c, prev) for c in self.committed)
            elig = [i for i in self.live() if self.committed[i] >= lv]
            prev = lv
            if amount == 0 or not elig:
                continue
            if len(elig) == 1 or not ranks:
                winners = elig if len(elig) == 1 else [self.live()[0]]
            else:
                best = max(tuple(ranks[i]["score"]) for i in elig)
                winners = [i for i in elig if tuple(ranks[i]["score"]) == best]
            share, odd = divmod(amount, len(winners))
            order = sorted(winners, key=lambda s: (s - self.button - 1) % self.n)
            shares = {s: share for s in winners}
            for s in order[:odd]:
                shares[s] += 1
            if pots and pots[-1]["eligible"] == elig and pots[-1]["winners"] == winners:
                pots[-1]["amount"] += amount  # merge identical layers (one pot per distinct eligible set)
                for s, v in shares.items():
                    pots[-1]["shares"][s] += v
            else:
                pots.append({"amount": amount, "eligible": elig, "winners": winners, "shares": shares})
        return pots
