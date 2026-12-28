"""Ways of writing the same person, and how to find them in a text."""

from __future__ import annotations

import re
from functools import lru_cache

from .world import FIRST, Person, plain


@lru_cache(maxsize=200_000)
def tokens(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[^\W_]+", plain(text).lower()))


def near(a: str, b: str) -> bool:
    """The same word but for one slip: two letters swapped, one changed, one more or one less."""
    if a == b:
        return True
    if min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        return len(d) == 1 or len(d) == 2 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]]
    short, long = sorted((a, b), key=len)
    return any(long[:i] + long[i + 1 :] == short for i in range(len(long)))


def exact(p: Person, text: str) -> bool:
    """Letter by letter, as a search box does."""
    return any(x in text for x in (p.name, p.dni, p.phone, p.email, p.contract))


def identifiers(p: Person, text: str) -> bool:
    """Numbers and addresses that belong to one person only, however they are written."""
    low = plain(text).lower()
    digits = re.sub(r"(?<=\d)[ .-](?=\d)", "", low)
    return (
        p.phone.replace(" ", "") in digits
        or p.dni.lower() in low
        or re.search(rf"(?<![\w.]){re.escape(p.email)}", low) is not None
        or p.contract.lower() in low
    )


def home(p: Person, text: str) -> bool:
    return plain(p.address).lower() in plain(text).lower()


def named(p: Person, text: str) -> bool:
    """First name (or its short form) next to a surname, in any order, with or without accents and with a slip at most."""
    words = tokens(text)
    first = {plain(p.first).lower(), *([plain(FIRST[p.first]).lower()] if FIRST[p.first] else [])}
    last1, last2 = plain(p.last1).lower(), plain(p.last2).lower()
    for i, w in enumerate(words):
        if not any(near(f, w) for f in first):
            continue
        after, before = words[i + 1 : i + 3], words[max(0, i - 2) : i]
        if after and near(last1, after[0]) and (len(after) < 2 or near(last2, after[1]) or not _surname(after[1])):
            return True
        if len(before) == 2 and near(last1, before[0]) and near(last2, before[1]):
            return True
    return False


@lru_cache(maxsize=50_000)
def _surname(word: str) -> bool:
    from .world import LAST

    return any(near(plain(x).lower(), word) for x in LAST)


@lru_cache(maxsize=1_000_000)
def tolerant(p: Person, text: str) -> bool:
    return identifiers(p, text) or home(p, text) or named(p, text)


def first_only(p: Person, text: str) -> bool:
    words = set(tokens(text))
    return plain(p.first).lower() in words or bool(FIRST[p.first]) and plain(FIRST[p.first]).lower() in words


def crumbs(p: Person, text: str) -> list[tuple[int, int]]:
    """What a language model leaves of a customer when it rewrites a message: the surnames alone, the street without the flat, half of the e-mail."""
    low = plain(text).lower()
    last1, last2 = plain(p.last1).lower(), plain(p.last2).lower()
    street = plain(p.address).lower().split(",")[0]
    patterns = [rf"{re.escape(street)}(?!\d)", rf"(?<![^\W_]){re.escape(p.email.split('.', 1)[1])}"]
    out = [m.span() for x in patterns for m in re.finditer(x, low)]
    for m in re.finditer(rf"(?<![^\W_]){last1} {last2}(?![^\W_])", low):
        before, after = tokens(low[: m.start()])[-1:], tokens(low[m.end() :])[:1]
        if not _firsts() & {*before, *after}:  # the surnames of somebody with another first name
            out.append(m.span())
    return out


@lru_cache(maxsize=1)
def _firsts() -> frozenset[str]:
    return frozenset(plain(x).lower() for pair in FIRST.items() for x in pair if x)


def level(p: Person, text: str) -> int:
    """How precisely the text points to this person: 4 an identifier, 3 both surnames, 2 one surname or a crumb, 1 the first name only, 0 nothing."""
    if identifiers(p, text) or home(p, text):
        return 4
    if named(p, text):
        words = tokens(text)
        last1, last2 = plain(p.last1).lower(), plain(p.last2).lower()
        return 3 if any(near(last1, a) and near(last2, b) for a, b in zip(words, words[1:], strict=False)) else 2
    if crumbs(p, text):
        return 2
    return 1 if first_only(p, text) else 0


def name_spans(p: Person, text: str) -> list[tuple[int, int]]:
    """Where their name is: the first name next to a surname or, if nowhere, alone."""
    low = plain(text).lower()
    if len(low) != len(text):
        return []
    full = named(p, text)
    firsts = {plain(p.first).lower(), *([plain(FIRST[p.first]).lower()] if FIRST[p.first] else [])}
    lasts = [plain(p.last1).lower(), plain(p.last2).lower()]
    words, out = [(m.group(), *m.span()) for m in re.finditer(r"[^\W_]+", low)], []
    for i, (w, a, b) in enumerate(words):
        if not any(near(f, w) if full else f == w for f in firsts):
            continue
        start, end = a, b
        for v, _, e in words[i + 1 : i + 3]:
            if not any(near(x, v) for x in lasts):
                break
            end = e
        if i > 1 and near(lasts[0], words[i - 2][0]) and near(lasts[1], words[i - 1][0]):
            start = words[i - 2][1]
        if not full or end > b or start < a:
            out.append((start, end))
    return out


def spans(p: Person, text: str) -> list[tuple[int, int]]:
    """Everything in the text that points to this person."""
    low = plain(text).lower()
    if len(low) != len(text):
        return []
    phone = r"[ .-]?".join(p.phone.replace(" ", ""))
    out = [m.span() for x in (phone, *(re.escape(plain(y).lower()) for y in (p.dni, p.contract, p.email, p.address))) for m in re.finditer(x, low)]
    out += crumbs(p, text)
    if not out or named(p, text):
        out += name_spans(p, text)
    joined: list[tuple[int, int]] = []
    for a, b in sorted(set(out)):
        if joined and a <= joined[-1][1]:
            joined[-1] = (joined[-1][0], max(b, joined[-1][1]))
        else:
            joined.append((a, b))
    return joined
