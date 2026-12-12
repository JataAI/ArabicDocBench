"""Digit normalization shared by the ``*_next`` / ``*_v2`` scorers.

A number means the same thing whichever digit set it is written in. Every scorer reads the reference and
the output through :func:`fold_digits` before it compares anything, so a digit-set change is free and a
changed digit is caught whichever set it is written in.

Naming used here: *Indian digits* are ``٠١٢٣٤٥٦٧٨٩`` (Unicode "Arabic-Indic digits", U+0660 to U+0669) and
*Arabic digits* are ``0123456789``.

* A decimal digit of any other script (Indian ``٥``, Persian ``۵``, Devanagari ``५``, Thai ``๕``) reads as
  its Arabic digit.
* The Arabic decimal separator ``٫`` (U+066B) and thousands separator ``٬`` (U+066C) between two digits read
  as ``.`` and ``,`` (``١٢٬٣٤٥٫٦`` reads ``12,345.6``).


:func:`fold_digits` is those two rules; ``text_next`` applied them on its own and now calls it, so the scorers
cannot drift apart. The table, chart, form and formatting scorers read through :func:`fold_number_text`, which
first drops the invisible direction marks (LRM, RLM, ALM, the embedding, override and isolate controls): they
carry no content, and a number wrapped in them would otherwise not read as a number.

:func:`fold_arabic_spelling` makes four Arabic spelling conventions one (tanween position, tatweel, Persian
kaf and yeh, dotless final yeh); every scorer reads through it.

:func:`fold_number_pair_order` is separate and used by the text scorer only: in Arabic text a number pair
around a slash reads the same in either order.

All folds are idempotent and return an ASCII string unchanged.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from typing import Any

__all__ = [
    "fold_arabic_spelling",
    "fold_digits",
    "fold_number_pair_order",
    "fold_number_text",
    "fold_number_text_deep",
    "strip_direction_marks",
]

# U+061C ARABIC LETTER MARK, U+200E/F LRM and RLM, U+202A-E embeddings and overrides, U+2066-9 isolates
_DIRECTION_MARKS = dict.fromkeys([0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)])
_ARABIC_DECIMAL = re.compile("(?<=[0-9])\u066b(?=[0-9])")
_ARABIC_THOUSANDS = re.compile("(?<=[0-9])\u066c(?=[0-9])")


def fold_digits(text: str) -> str:
    """``text`` with every decimal digit written as an Arabic digit (0-9) and the Arabic decimal and thousands
    separators between two digits written as ``.`` and ``,``."""
    if text.isascii():
        return text
    out = text
    if any(ch.isdecimal() and not ch.isascii() for ch in out):
        out = "".join(str(unicodedata.decimal(ch)) if ch.isdecimal() and not ch.isascii() else ch for ch in out)
    if "\u066b" in out:
        out = _ARABIC_DECIMAL.sub(".", out)
    if "\u066c" in out:
        out = _ARABIC_THOUSANDS.sub(",", out)
    return out


# Two whole numbers around one slash, not part of a longer chain (a date such as 30/06/2022 is left alone).
_NUMBER_PAIR = re.compile(r"(?<![0-9/.,])([0-9]+)[ \t]*/[ \t]*([0-9]+)(?![0-9/]|[.,][0-9])")
_ARABIC_LETTER = re.compile("[\u0621-\u064a\u066e-\u06d3]")


def fold_number_pair_order(text: str) -> str:
    """``text`` with every number pair around a slash written smaller number first, in a text with Arabic letters.

    A volume/page citation printed with the page on the left and the volume on the right is typed ``22/2``
    by a parser that follows the page left to right and ``2/22`` by one that follows the reading order;
    references use both, sometimes on the same page. Both are the same citation, so both sides are read
    through this fold and either order matches. It expects Arabic digits (apply :func:`fold_digits` first),
    drops the spaces around the slash, and leaves a text without Arabic letters untouched.
    """
    if text.isascii() or "/" not in text or not _ARABIC_LETTER.search(text):
        return text

    def ordered(m: re.Match[str]) -> str:
        first, second = m.group(1), m.group(2)
        return f"{second}/{first}" if int(second) < int(first) else f"{first}/{second}"

    return _NUMBER_PAIR.sub(ordered, text)


_TANWEEN_BEFORE_ALEF = re.compile("\u064b([\u0627\u0649])")
# tatweel (the stretching stroke) is dropped; Persian kaf and yeh, and alef maksura, read as Arabic kaf and yeh
_ARABIC_SPELLING = {0x0640: None, 0x06A9: 0x0643, 0x06CC: 0x064A, 0x0649: 0x064A}


def fold_arabic_spelling(text: str) -> str:
    """``text`` with four Arabic spelling conventions made one, so either form matches the other.

    None of them changes the word; printed books, typists and parsers simply differ:

    * tanween fath written before or after its alef (``خصمًا`` / ``خصماً``): read after it;
    * a word stretched with tatweel (``المــائدة`` / ``المائدة``): the stretch is dropped;
    * Persian kaf and yeh typed for the Arabic letters (``ک`` / ``ك``, ``ی`` / ``ي``): they look the same;
    * a final yeh printed without its dots (``فى`` / ``في``): alef maksura reads as yeh.

    Other diacritics are left alone: a dropped or changed vowel mark is still a difference.
    """
    if text.isascii():
        return text
    return _TANWEEN_BEFORE_ALEF.sub("\\1\u064b", text).translate(_ARABIC_SPELLING)


def strip_direction_marks(text: str) -> str:
    """``text`` without the invisible direction marks (LRM, RLM, ALM, embeddings, overrides, isolates)."""
    return text if text.isascii() else text.translate(_DIRECTION_MARKS)


def fold_number_text(text: str) -> str:
    """Direction marks dropped, then :func:`fold_digits` and :func:`fold_arabic_spelling`: what the table, chart,
    form and formatting scorers read."""
    return text if text.isascii() else fold_arabic_spelling(fold_digits(strip_direction_marks(text)))


def fold_number_text_deep(value: Any) -> Any:
    """:func:`fold_number_text` applied to every string inside nested mappings, lists and tuples (keys untouched)."""
    if isinstance(value, str):
        return fold_number_text(value)
    if isinstance(value, Mapping):
        return {k: fold_number_text_deep(v) for k, v in value.items()}
    if isinstance(value, list):
        return [fold_number_text_deep(v) for v in value]
    if isinstance(value, tuple):
        return tuple(fold_number_text_deep(v) for v in value)
    return value
