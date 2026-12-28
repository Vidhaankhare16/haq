"""Compare Indian names across spellings and across Devanagari and Latin script."""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

CONS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ",
                "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l v sh sh s h l".split()))
VOWEL = {"अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u", "ऋ": "ri", "ए": "e", "ऐ": "ai",
         "ओ": "o", "औ": "au", "ऑ": "o"}
SIGN = {"ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri", "े": "e", "ै": "ai", "ो": "o",
        "ौ": "au", "ॉ": "o"}
NUKTA = {"ड": "r", "ढ": "rh", "ज": "z", "फ": "f"}
HONORIFICS = {"shri", "shree", "sri", "smt", "shrimati", "srimati", "kumari", "ku", "late", "mr", "mrs", "sw",
              "svargiy", "श्री", "श्रीमती", "स्व", "कुमारी", "कु"}
# Words that mark a relationship, not a name. Everything from the word onwards is dropped.
RELATION = re.compile(
    r"\b(w/o|s/o|d/o|h/o|wife|husband|son|daughter|widow|spouse|joint)\b.*|(पत्नी|पति|पुत्र|पुत्री|पिता|विधवा).*", re.I)


def romanise(text: str) -> str:
    """Rough Devanagari to Latin, good enough to compare names."""
    text = unicodedata.normalize("NFD", text)
    out, i = [], 0
    while i < len(text):
        c = text[i]
        if c in CONS:
            latin, i = CONS[c], i + 1
            if i < len(text) and text[i] == "़":
                latin, i = NUKTA.get(c, latin), i + 1
            nxt = text[i] if i < len(text) else ""
            if nxt == "्":
                i += 1
            elif nxt in SIGN:
                latin, i = latin + SIGN[nxt], i + 1
            elif nxt in CONS or nxt in VOWEL or nxt in ("ं", "ँ"):
                latin += "a"          # inherent vowel, silent at the end of a word
            out.append(latin)
        else:
            out.append(VOWEL.get(c, "n" if c in "ंँ" else "" if c in "ः़" else c))
            i += 1
    return "".join(out)


def words(name: str) -> list[str]:
    name = re.sub(r"[(\[].*?[)\]]", " ", name)
    name = RELATION.sub(" ", name)
    parts = [w for w in re.split(r"[\s.,;:|।/&-]+", name) if w]
    parts = [w for w in parts if w.lower() not in HONORIFICS]
    return [romanise(w).lower() for w in parts]


def sound(word: str) -> str:
    """Collapse spellings that sound alike: Seeta/Sita, Laxmi/Lakshmi, Vishnu/Bishnu, Vijay/Bijay."""
    w = re.sub(r"[^a-z]", "", word.lower())
    for a, b in (("ksh", "ks"), ("x", "ks"), ("chh", "c"), ("ch", "c"), ("sh", "s"), ("ph", "f"), ("ee", "i"),
                 ("oo", "u"), ("ou", "au"), ("w", "v"), ("z", "j"), ("y", "i"), ("q", "k"), ("b", "v")):
        w = w.replace(a, b)
    w = re.sub(r"(.)\1+", r"\1", w)
    return w[:-1] if len(w) > 3 and w.endswith("a") else w


def skeleton(word: str) -> str:
    """Consonants only, aspiration ignored."""
    s = re.sub(r"(?<=[kgcjtdpb])h", "", sound(word))
    return s[:1] + re.sub(r"[aeiou]", "", s[1:])


def word_score(a: str, b: str) -> float:
    if a == b or sound(a) == sound(b):
        return 1.0
    score = SequenceMatcher(None, sound(a), sound(b)).ratio()
    # Same consonants in the same order: a vowel or schwa difference such as Budhram/Budharam.
    if skeleton(a) == skeleton(b) and len(skeleton(a)) >= 3:
        score = max(score, 0.9)
    return score


def similarity(a: str, b: str) -> float:
    """0 to 1, as `compare`. A dropped dot under a Devanagari letter (उडके for उड़के) does not count as a difference."""
    bare = [unicodedata.normalize("NFD", t).replace("़", "") for t in (a, b)]
    return max(compare(a, b), compare(*bare))


def compare(a: str, b: str) -> float:
    """0 to 1. The weakest given-name word decides, so Sita Markam and Rita Markam do not match."""
    x, y = words(a), words(b)
    if not x or not y:
        return 0.0
    if sound("".join(x)) == sound("".join(y)):      # Shivcharan / Shiv Charan
        return 1.0
    if len(x) > len(y):
        x, y = y, x
    left, scores = list(y), []
    for w in x:
        best = max(left, key=lambda v: word_score(w, v))
        scores.append(word_score(w, best))
        left.remove(best)
    score = min(scores)
    # A missing word is common ("Sita Bai" and "Sita Bai Markam") but a lone surname proves nothing.
    if left:
        score *= 0.93 if len(x) > 1 else 0.8
    return round(score, 3)


SAME, MAYBE = 0.84, 0.68


def match_people(title: list[str], record: list[str]) -> tuple[list, list[str], list[str]]:
    """Pair people one to one, best first. Returns (pairs with score, only in title, only in record)."""
    scored = sorted(((similarity(a, b), i, j) for i, a in enumerate(title) for j, b in enumerate(record)),
                    reverse=True)
    used_a, used_b, pairs = set(), set(), []
    for s, i, j in scored:
        if s >= MAYBE and i not in used_a and j not in used_b:
            pairs.append((title[i], record[j], s))
            used_a.add(i)
            used_b.add(j)
    # An unmatched name on each side is more likely a misread name than one person lost and another added. Pair them
    # with their low score, so that the caller asks a person. Only names beyond the number in the record count as lost.
    for s, i, j in scored:
        if i not in used_a and j not in used_b:
            pairs.append((title[i], record[j], s))
            used_a.add(i)
            used_b.add(j)
    return (pairs, [a for i, a in enumerate(title) if i not in used_a],
            [b for j, b in enumerate(record) if j not in used_b])
