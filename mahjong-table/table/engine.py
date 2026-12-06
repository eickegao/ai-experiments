"""Mahjong engine for the push-down-win (推倒胡) ruleset in the design doc. Pure Python, seeded, no dependencies.

Tiles are strings: "1m".."9m" (characters 万), "1p".."9p" (dots 筒), "1s".."9s" (bamboo 条), winds "E" "S" "W" "N",
dragons "C" (red 中), "F" (green 發), "P" (white 白). 136 tiles, no flowers. Chow (吃) only from the player on your left
(the previous seat); priority win > pung/kong > chow.

The engine is the referee. `Hand.play(decide)` runs one hand and calls `decide(seat, kind, view)` for every choice:
  kind "turn":  view["options"] = {"win": bool, "kong": [tile...], "discard": [tile...]}
                answer {"type": "win"} | {"type": "kong", "tile": t} | {"type": "discard", "tile": t}
  kind "claim": view["tile"] = the discard, view["options"] = subset of ["win", "kong", "pung", "chow 4s-5s-6s", ...]
                answer {"type": "win" | "kong" | "pung" | "pass"} or {"type": "chow", "tile": "4s-5s-6s"}
The answer must be legal (the runner retries and falls back); extra keys (say_zh, think_en, ...) are copied into the
event the answer produced, so the log carries the talk next to the move.
"""
from __future__ import annotations

import random
from collections import Counter

SUITS = "mps"
HONORS = ["E", "S", "W", "N", "C", "F", "P"]
KINDS = [f"{n}{s}" for s in SUITS for n in range(1, 10)] + HONORS
ORDER = {t: i for i, t in enumerate(KINDS)}
ZH = {**{f"{n}m": f"{'一二三四五六七八九'[n-1]}万" for n in range(1, 10)},
      **{f"{n}p": f"{'一二三四五六七八九'[n-1]}筒" for n in range(1, 10)},
      **{f"{n}s": f"{'一二三四五六七八九'[n-1]}条" for n in range(1, 10)},
      "E": "东风", "S": "南风", "W": "西风", "N": "北风", "C": "红中", "F": "发财", "P": "白板"}
SEAT_WINDS = ["East", "South", "West", "North"]


def sort_tiles(tiles):
    return sorted(tiles, key=ORDER.__getitem__)


def _sets(c: Counter, pungs_only: bool) -> bool:
    """Can the counter be split entirely into pungs (and runs unless pungs_only)?"""
    t = next((k for k in KINDS if c[k]), None)
    if t is None:
        return True
    if c[t] >= 3:
        c[t] -= 3
        ok = _sets(c, pungs_only)
        c[t] += 3
        if ok:
            return True
    if not pungs_only and t[-1] in SUITS and int(t[0]) <= 7:
        a, b = f"{int(t[0])+1}{t[1]}", f"{int(t[0])+2}{t[1]}"
        if c[a] and c[b]:
            for x in (t, a, b):
                c[x] -= 1
            ok = _sets(c, pungs_only)
            for x in (t, a, b):
                c[x] += 1
            if ok:
                return True
    return False


def chow_runs(hand, tile) -> list[list[str]]:
    """Runs of three in the discard's suit that use the discard plus two tiles from `hand`."""
    if tile[-1] not in SUITS or len(tile) != 2:
        return []
    n, su = int(tile[0]), tile[1]
    out = []
    for start in (n - 2, n - 1, n):
        if 1 <= start <= 7:
            run = [f"{start + i}{su}" for i in range(3)]
            if all(x in hand for x in run if x != tile):
                out.append(run)
    return out


def is_standard_win(tiles, pungs_only=False) -> bool:
    if len(tiles) % 3 != 2:
        return False
    c = Counter(tiles)
    for p in [k for k in KINDS if c[k] >= 2]:
        c[p] -= 2
        ok = _sets(c, pungs_only)
        c[p] += 2
        if ok:
            return True
    return False


def is_seven_pairs(tiles) -> bool:
    return len(tiles) == 14 and all(v % 2 == 0 for v in Counter(tiles).values())


def is_win(tiles) -> bool:
    """tiles: the concealed tiles including the winning tile (melds already removed)."""
    return is_standard_win(tiles) or is_seven_pairs(tiles)


def score(concealed, melds, self_draw=False, kong_bloom=False):
    """Returns (points, flags). Base 1, doubled for each flag."""
    flags = []
    if self_draw:
        flags.append("self_draw")
    every = list(concealed) + [t for m in melds for t in m["tiles"]]
    suits = {t[1] if t[-1] in SUITS and len(t) == 2 else "z" for t in every}
    if len(suits) == 1 and "z" not in suits:
        flags.append("full_flush")
    seven = not melds and is_seven_pairs(concealed) and not is_standard_win(concealed)
    if seven:
        flags.append("seven_pairs")
    elif not any(m["kind"] == "chow" for m in melds) and is_standard_win(concealed, pungs_only=True):
        flags.append("all_pungs")
    if kong_bloom:
        flags.append("kong_bloom")
    return 2 ** len(flags), flags


class Hand:
    def __init__(self, seed: int, dealer: int = 0, start_scores=(0, 0, 0, 0)):
        self.rng = random.Random(seed)
        self.seed, self.dealer = seed, dealer
        wall = [t for t in KINDS for _ in range(4)]
        self.rng.shuffle(wall)
        self.wall = wall
        self.hands = [[] for _ in range(4)]
        self.melds = [[] for _ in range(4)]       # {"kind": chow|pung|exposed_kong|concealed_kong|added_kong, "tiles": [...], "from": seat|None}
        self.discards = [[] for _ in range(4)]    # tiles still in front of a seat (claimed ones removed)
        self.scores = list(start_scores)
        self.events: list[dict] = []
        self.result: dict | None = None
        for _ in range(13):
            for s in range(4):
                self.hands[s].append(self.wall.pop(0))
        for s in range(4):
            self.hands[s] = sort_tiles(self.hands[s])
        self._log("deal", None, dealer=dealer, hands=[list(h) for h in self.hands], wall=len(self.wall))

    # ---- views and options -------------------------------------------------------------------------------------
    def _log(self, t, seat, **kw):
        ev = {"i": len(self.events), "t": t, "seat": seat, **kw}
        self.events.append(ev)
        return ev

    def view(self, seat: int) -> dict:
        """What one seat may see: its own tiles, everybody's public tiles. Concealed kongs show as concealed."""
        pub = []
        for s in range(4):
            pub.append([{"kind": m["kind"], "tiles": m["tiles"] if m["kind"] != "concealed_kong" else ["?"] * 4}
                        if s != seat else m for m in self.melds[s]])
        return {"seat": seat, "dealer": self.dealer, "hand": sort_tiles(self.hands[seat]), "melds": pub,
                "discards": [list(d) for d in self.discards], "hand_sizes": [len(h) for h in self.hands],
                "wall": len(self.wall), "scores": list(self.scores)}

    def turn_options(self, seat: int, drawn: str | None) -> dict:
        h = self.hands[seat]
        c = Counter(h)
        kong = sorted({t for t, n in c.items() if n == 4} |
                      {m["tiles"][0] for m in self.melds[seat] if m["kind"] == "pung" and c[m["tiles"][0]]},
                      key=ORDER.__getitem__)
        kong = kong if self.wall else []          # a kong needs a replacement tile
        return {"win": drawn is not None and is_win(h), "kong": kong, "discard": sort_tiles(set(h)), "drawn": drawn}

    def claim_options(self, seat: int, tile: str, chow: bool = False) -> list[str]:
        """chow=True when `seat` sits right after the discarder (only that seat may chow)."""
        h = self.hands[seat]
        n = h.count(tile)
        opts = []
        if is_win(h + [tile]):
            opts.append("win")
        if n == 3 and self.wall:
            opts.append("kong")
        if n >= 2:
            opts.append("pung")
        if chow:
            opts += [f"chow {'-'.join(r)}" for r in chow_runs(h, tile)]
        return opts

    # ---- the hand ----------------------------------------------------------------------------------------------
    def _draw(self, seat, from_end=False):
        if not self.wall:
            return None
        t = self.wall.pop() if from_end else self.wall.pop(0)
        self.hands[seat].append(t)
        self._log("draw", seat, tile=t, replacement=from_end, wall=len(self.wall))
        return t

    def _finish(self, winner, tile, frm, concealed, self_draw, kong_bloom, answer):
        pts, flags = score(concealed, self.melds[winner], self_draw=self_draw, kong_bloom=kong_bloom)
        pay = [0, 0, 0, 0]
        if self_draw:
            for s in range(4):
                if s != winner:
                    pay[s] -= pts
                    pay[winner] += pts
        else:
            pay[frm] -= pts
            pay[winner] += pts
        self.scores = [a + b for a, b in zip(self.scores, pay)]
        self.result = {"type": "win", "winner": winner, "tile": tile, "from": frm, "self_draw": self_draw,
                       "points": pts, "flags": flags, "payments": pay, "scores": list(self.scores),
                       "hand": sort_tiles(concealed), "melds": self.melds[winner]}
        self._log("win", winner, **{k: v for k, v in self.result.items() if k != "type"}, **_extras(answer))

    def play(self, decide, max_events=2000) -> dict:
        seat, need_draw, kong_draw = self.dealer, True, False
        while len(self.events) < max_events:
            drawn = None
            if need_draw:
                drawn = self._draw(seat, from_end=kong_draw)
                if drawn is None:
                    self.result = {"type": "exhaustive_draw", "scores": list(self.scores)}
                    self._log("exhaustive_draw", None, scores=list(self.scores))
                    return self.result
            # own turn: win, kong, or discard
            while True:
                opts = self.turn_options(seat, drawn)
                v = self.view(seat)
                v["options"] = opts
                a = decide(seat, "turn", v)
                if a["type"] == "win":
                    assert opts["win"], "illegal win"
                    self._finish(seat, drawn, None, list(self.hands[seat]), True, kong_draw, a)
                    return self.result
                if a["type"] == "kong":
                    t = a["tile"]
                    assert t in opts["kong"], "illegal kong"
                    pung = next((m for m in self.melds[seat] if m["kind"] == "pung" and m["tiles"][0] == t), None)
                    if pung:
                        self.hands[seat].remove(t)
                        pung["kind"], pung["tiles"] = "added_kong", [t] * 4
                        self._log("kong", seat, kind="added_kong", tile=t, **_extras(a))
                    else:
                        for _ in range(4):
                            self.hands[seat].remove(t)
                        self.melds[seat].append({"kind": "concealed_kong", "tiles": [t] * 4, "from": None})
                        self._log("kong", seat, kind="concealed_kong", tile=t, **_extras(a))
                    drawn = self._draw(seat, from_end=True)
                    kong_draw = True
                    continue
                t = a["tile"]
                assert a["type"] == "discard" and t in self.hands[seat], "illegal discard"
                break
            kong_draw = False
            self.hands[seat].remove(t)
            self.hands[seat] = sort_tiles(self.hands[seat])
            self.discards[seat].append(t)
            self._log("discard", seat, tile=t, **_extras(a))
            # claims: ask seats that can win first (turn order), then the one seat that can pung/kong
            order = [(seat + k) % 4 for k in (1, 2, 3)]
            cand = {s: self.claim_options(s, t, chow=(s == order[0])) for s in order}
            asked = {}
            for s in order:
                if "win" in cand[s]:
                    v = self.view(s)
                    v.update(options=cand[s], tile=t, discarder=seat)
                    asked[s] = decide(s, "claim", v)
                    if asked[s]["type"] == "win":
                        self.discards[seat].pop()
                        self._finish(s, t, seat, self.hands[s] + [t], False, False, asked[s])
                        return self.result
            # then the one seat that can pung/kong, then the next seat for a chow (a seat with both is asked once)
            claimer = next((s for s in order if {"pung", "kong"} & set(cand[s])), None)
            chower = order[0] if any(o.startswith("chow ") for o in cand[order[0]]) else None
            taken = None
            for s in dict.fromkeys(x for x in (claimer, chower) if x is not None):
                a2 = asked.get(s)
                if a2 is None:
                    v = self.view(s)
                    v.update(options=cand[s], tile=t, discarder=seat)
                    a2 = asked[s] = decide(s, "claim", v)
                if a2["type"] != "pass":
                    taken = (s, a2)
                    break
            if taken:
                s, a2 = taken
                if a2["type"] == "chow":
                    assert f"chow {a2.get('tile')}" in cand[s], "illegal chow"
                    run = a2["tile"].split("-")
                    for x in run:
                        if x != t:
                            self.hands[s].remove(x)
                    self.discards[seat].pop()
                    self.melds[s].append({"kind": "chow", "tiles": run, "from": seat})
                    self._log("chow", s, tile=t, run=run, frm=seat, **_extras(a2))
                    seat, need_draw, kong_draw = s, False, False
                    continue
                assert a2["type"] in ("pung", "kong") and a2["type"] in cand[s], "illegal claim"
                k = 2 if a2["type"] == "pung" else 3
                for _ in range(k):
                    self.hands[s].remove(t)
                self.discards[seat].pop()
                kind = "pung" if k == 2 else "exposed_kong"
                self.melds[s].append({"kind": kind, "tiles": [t] * (k + 1), "from": seat})
                self._log(a2["type"], s, tile=t, frm=seat, **_extras(a2))
                seat = s
                need_draw, kong_draw = (k == 3), (k == 3)
                continue
            seat, need_draw = (seat + 1) % 4, True
        raise RuntimeError("hand did not finish")


def _extras(answer: dict) -> dict:
    return {k: v for k, v in answer.items() if k not in ("type", "tile")}
