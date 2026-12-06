"""Cards and hand evaluation for Texas hold'em.

Cards are two-character codes: rank 23456789TJQKA + suit shdc, e.g. "As", "Td", "7c".
`best_hand(cards)` takes 5-7 cards and returns (score, five_cards, category); a higher score tuple wins.
"""
from __future__ import annotations

import random
from collections import Counter
from itertools import combinations

RANKS = "23456789TJQKA"
SUITS = "shdc"
RANK_VALUE = {r: i + 2 for i, r in enumerate(RANKS)}

# category index -> (English, Chinese)
CATEGORIES = [
    ("high card", "高牌"),
    ("one pair", "一对"),
    ("two pair", "两对"),
    ("three of a kind", "三条"),
    ("straight", "顺子"),
    ("flush", "同花"),
    ("full house", "葫芦"),
    ("four of a kind", "四条"),
    ("straight flush", "同花顺"),
]

SUIT_ZH = {"s": "黑桃", "h": "红桃", "d": "方块", "c": "梅花"}
RANK_ZH = {"T": "10", "J": "J", "Q": "Q", "K": "K", "A": "A"}


def new_deck(rng: random.Random) -> list[str]:
    deck = [r + s for r in RANKS for s in SUITS]
    rng.shuffle(deck)
    return deck


def card_zh(c: str) -> str:
    return SUIT_ZH[c[1]] + RANK_ZH.get(c[0], c[0])


def _score5(cards: tuple[str, ...]) -> tuple:
    vals = sorted((RANK_VALUE[c[0]] for c in cards), reverse=True)
    flush = len({c[1] for c in cards}) == 1
    uniq = sorted(set(vals), reverse=True)
    straight_high = 0
    if len(uniq) == 5:
        if uniq[0] - uniq[4] == 4:
            straight_high = uniq[0]
        elif uniq == [14, 5, 4, 3, 2]:  # wheel A-2-3-4-5
            straight_high = 5
    counts = Counter(vals)
    # ranks ordered by (count, value) so pairs/trips come first
    ordered = sorted(counts, key=lambda v: (counts[v], v), reverse=True)
    shape = sorted(counts.values(), reverse=True)
    if straight_high and flush:
        return (8, straight_high)
    if shape == [4, 1]:
        return (7, *ordered)
    if shape == [3, 2]:
        return (6, *ordered)
    if flush:
        return (5, *vals)
    if straight_high:
        return (4, straight_high)
    if shape == [3, 1, 1]:
        return (3, *ordered)
    if shape == [2, 2, 1]:
        return (2, *ordered)
    if shape == [2, 1, 1, 1]:
        return (1, *ordered)
    return (0, *vals)


def best_hand(cards: list[str]) -> tuple[tuple, list[str], int]:
    if not 5 <= len(cards) <= 7:
        raise ValueError(f"need 5-7 cards, got {len(cards)}")
    best = None
    for five in combinations(cards, 5):
        s = _score5(five)
        if best is None or s > best[0]:
            best = (s, list(five))
    return best[0], best[1], best[0][0]


def describe(category: int, lang: str = "en") -> str:
    return CATEGORIES[category][0 if lang == "en" else 1]
