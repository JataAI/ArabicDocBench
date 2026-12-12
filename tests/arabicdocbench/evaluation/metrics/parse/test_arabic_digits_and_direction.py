"""Digit sets and right-to-left tables in the ``*_next`` / ``*_v2`` scorers.

Naming: Indian digits are ٠١٢٣٤٥٦٧٨٩, Arabic digits are 0123456789. A digit-set change is free in every scorer,
a changed digit costs the same in either set, and a table written with its columns in reverse order (row labels
last) reads as the same table.
"""

from __future__ import annotations

import pytest

from arabicdocbench.evaluation.metrics.parse.digit_normalization import (
    fold_digits,
    fold_number_text,
    fold_number_text_deep,
    strip_direction_marks,
)
from arabicdocbench.evaluation.metrics.parse.formatting_v2 import score_formatting
from arabicdocbench.evaluation.metrics.parse.table_next import score_table_next
from arabicdocbench.evaluation.metrics.parse.text_next import score_text_next

INDIAN = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
PERSIAN = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
RLM, LRM = "‏", "‎"


def indian(s: str) -> str:
    return s.translate(INDIAN)


ROWS = [
    ["البند", "2023", "2024"],
    ["الإيرادات", "1,250", "1,480"],
    ["المصروفات", "930", "1,015"],
    ["صافي الربح", "320", "465"],
    ["الأصول", "8,700", "9,120"],
    ["الالتزامات", "4,150", "4,300"],
]


def html(rows: list[list[str]], *, th: bool = True) -> str:
    out = []
    for i, r in enumerate(rows):
        tag = "th" if th and i == 0 else "td"
        out.append("<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in r) + "</tr>")
    return "<table>" + "".join(out) + "</table>"


def pipe(rows: list[list[str]]) -> str:
    head = "| " + " | ".join(rows[0]) + " |\n|" + "---|" * len(rows[0])
    return head + "\n" + "\n".join("| " + " | ".join(r) + " |" for r in rows[1:])


def each(rows: list[list[str]], fn) -> list[list[str]]:  # type: ignore[no-untyped-def]
    return [[fn(c) for c in r] for r in rows]


def mirrored(rows: list[list[str]]) -> list[list[str]]:
    return [list(reversed(r)) for r in rows]


def changed(rows: list[list[str]], old: str, new: str) -> list[list[str]]:
    return [[new if c == old else c for c in r] for r in rows]


WRONG = changed(ROWS, "1,250", "1,350")
ONE_WRONG_DIGIT = score_table_next(html(ROWS), html(WRONG)).score


# ---------------------------------------------------------------------------
# the shared fold
# ---------------------------------------------------------------------------


def test_fold_digits_reads_other_digit_sets_as_arabic_digits() -> None:
    assert fold_digits("١٢٥٠") == "1250"
    assert fold_digits("۱۲۵۰") == "1250"  # Persian
    assert fold_digits("१२५०") == "1250"  # Devanagari
    assert fold_digits("عام ٢٠٢٤ و2023") == "عام 2024 و2023"


def test_fold_digits_reads_arabic_separators_between_digits_only() -> None:
    assert fold_digits("١٢٬٣٤٥٫٦") == "12,345.6"
    assert fold_digits("12٬345٫6") == "12,345.6"
    assert fold_digits("٫ ٬") == "٫ ٬"  # not between digits: left as written


def test_fold_leaves_ascii_untouched_and_is_idempotent() -> None:
    text = "Total 1,250.50 (2024)"
    assert fold_digits(text) is text
    assert fold_number_text(text) is text
    once = fold_number_text(f"{RLM}١٢٬٣٤٥٫٦{LRM} ريال")
    assert once == "12,345.6 ريال"
    assert fold_number_text(once) == once


def test_fold_digits_keeps_letters_marks_and_the_arabic_percent_sign() -> None:
    assert fold_digits("يُقصد بها ٥٠٪") == "يُقصد بها 50٪"


def test_strip_direction_marks_drops_only_the_invisible_controls() -> None:
    assert strip_direction_marks(f"‫{RLM}الاسم{LRM}‬ ⁧x⁩ ؜") == "الاسم x "
    assert fold_digits(f"{RLM}١٢") == f"{RLM}12"  # the digit fold alone keeps them


def test_fold_number_text_deep_maps_values_not_keys() -> None:
    assert fold_number_text_deep({"١": ["٢", ("٣", 4, None)], "n": 5}) == {"١": ["2", ("3", 4, None)], "n": 5}


# ---------------------------------------------------------------------------
# tables: digit sets
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("render", [html, pipe, lambda rows: html(rows, th=False)])
def test_table_digit_set_change_is_free(render) -> None:  # type: ignore[no-untyped-def]
    arabic, indian_rows = render(ROWS), render(each(ROWS, indian))
    assert score_table_next(arabic, indian_rows).score == 1.0
    assert score_table_next(indian_rows, arabic).score == 1.0
    assert score_table_next(indian_rows, indian_rows).score == 1.0
    assert score_table_next(arabic, render(each(ROWS, lambda c: c.translate(PERSIAN)))).score == 1.0


@pytest.mark.parametrize("render", [html, pipe, lambda rows: html(rows, th=False)])
def test_table_wrong_digit_costs_the_same_in_either_digit_set(render) -> None:  # type: ignore[no-untyped-def]
    arabic = score_table_next(render(ROWS), render(WRONG))
    both_indian = score_table_next(render(each(ROWS, indian)), render(each(WRONG, indian)))
    mixed = score_table_next(render(ROWS), render(each(WRONG, indian)))
    assert arabic.score <= 0.9
    assert both_indian.score == pytest.approx(arabic.score)
    assert mixed.score == pytest.approx(arabic.score)
    assert both_indian.events.critical == arabic.events.critical >= 1


def test_table_arabic_separators_read_as_the_same_number() -> None:
    ref = html([["البند", "القيمة"], ["أ", "1,250"], ["ب", "12.5"], ["ج", "7,300"]])
    out = html([["البند", "القيمة"], ["أ", "١٬٢٥٠"], ["ب", "١٢٫٥"], ["ج", "٧٬٣٠٠"]])
    assert score_table_next(ref, out).score == 1.0


def test_table_number_wrapped_in_direction_marks_is_the_same_number() -> None:
    out = html(each(ROWS, lambda c: f"{RLM}{c}{LRM}" if c[0].isdigit() else c))
    assert score_table_next(html(ROWS), out).score == 1.0


def test_table_year_headers_in_indian_digits_still_label_columns() -> None:
    ref = each(ROWS, indian)
    out = [ref[0], *([r[0], r[2], r[1]] for r in ref[1:])]  # values under the wrong year
    res = score_table_next(html(ref, th=False), html(out, th=False))
    assert res.score < 0.5
    assert res.events.critical >= 1


# ---------------------------------------------------------------------------
# tables: columns in reverse order (row labels last)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("render", [html, pipe, lambda rows: html(rows, th=False)])
def test_table_written_with_columns_in_reverse_order_is_the_same_table(render) -> None:  # type: ignore[no-untyped-def]
    res = score_table_next(render(ROWS), render(mirrored(ROWS)))
    assert res.score == 1.0
    assert (res.events.critical, res.events.major, res.events.minor) == (0, 0, 0)
    assert any(kind == "table mirrored" for kind, *_ in res.events.items)


def test_reference_written_with_columns_in_reverse_order() -> None:
    assert score_table_next(html(mirrored(ROWS)), html(ROWS)).score == 1.0
    assert score_table_next(html(mirrored(ROWS)), html(mirrored(ROWS))).score == 1.0


def test_mirrored_table_in_indian_digits() -> None:
    assert score_table_next(html(ROWS), html(mirrored(each(ROWS, indian)))).score == 1.0


def test_wrong_digit_in_a_mirrored_table_costs_what_it_costs_unmirrored() -> None:
    assert score_table_next(html(ROWS), html(mirrored(WRONG))).score == pytest.approx(ONE_WRONG_DIGIT)
    assert score_table_next(html(mirrored(ROWS)), html(mirrored(WRONG))).score == pytest.approx(ONE_WRONG_DIGIT)


def test_table_as_written_is_not_reported_as_mirrored() -> None:
    res = score_table_next(html(ROWS), html(ROWS))
    assert res.score == 1.0
    assert not any(kind == "table mirrored" for kind, *_ in res.events.items)


def test_value_columns_reordered_with_the_labels_in_place_is_still_an_error() -> None:
    wide = [[*r, str(1000 + 7 * i)] for i, r in enumerate(ROWS)]
    wide[0][3] = "2025"
    out = [[r[0], r[3], r[2], r[1]] for r in wide]  # labels first, the value columns in reverse order
    res = score_table_next(html(wide), html(out))
    assert res.score < 1.0
    assert any(kind == "column out of order" for kind, *_ in res.events.items)
    assert not any(kind == "table mirrored" for kind, *_ in res.events.items)


def test_two_value_columns_swapped_is_still_an_error() -> None:
    out = [[r[0], r[2], r[1]] for r in ROWS]
    assert score_table_next(html(ROWS), html(out)).score <= 0.95


def test_mirrored_table_with_a_spanning_header() -> None:
    ref = (
        "<table><tr><th rowspan='2'>البند</th><th colspan='2'>الإيرادات</th><th colspan='2'>الحصة</th></tr>"
        "<tr><th>2023</th><th>2024</th><th>2023</th><th>2024</th></tr>"
        "<tr><td>أوروبا</td><td>846</td><td>901</td><td>30.4</td><td>29.3</td></tr>"
        "<tr><td>آسيا</td><td>512</td><td>644</td><td>18.4</td><td>20.9</td></tr>"
        "<tr><td>أفريقيا</td><td>133</td><td>171</td><td>4.8</td><td>5.6</td></tr></table>"
    )
    out = (
        "<table><tr><th colspan='2'>الحصة</th><th colspan='2'>الإيرادات</th><th rowspan='2'>البند</th></tr>"
        "<tr><th>2024</th><th>2023</th><th>2024</th><th>2023</th></tr>"
        "<tr><td>29.3</td><td>30.4</td><td>901</td><td>846</td><td>أوروبا</td></tr>"
        "<tr><td>20.9</td><td>18.4</td><td>644</td><td>512</td><td>آسيا</td></tr>"
        "<tr><td>5.6</td><td>4.8</td><td>171</td><td>133</td><td>أفريقيا</td></tr></table>"
    )
    assert score_table_next(ref, out).score == 1.0
    wrong = out.replace("<td>901</td>", "<td>907</td>")
    assert score_table_next(ref, wrong).score <= 0.9


# ---------------------------------------------------------------------------
# text, formatting, charts, forms
# ---------------------------------------------------------------------------

TEXT = "بلغت الإيرادات 1250 ريال في عام 2024 بزيادة قدرها 18 في المئة عن العام السابق. " * 6


def test_text_digit_set_change_is_free_and_a_wrong_digit_is_not() -> None:
    assert score_text_next(TEXT, indian(TEXT)).score == 1.0
    wrong = TEXT.replace("1250", "1350", 1)
    assert score_text_next(indian(TEXT), indian(wrong)).score == pytest.approx(score_text_next(TEXT, wrong).score)


SUP_REF = "تبلغ المسافة 10<sup>9</sup> متر تقريبا.\n\nتبلغ الكتلة 10<sup>6</sup> كغ تقريبا."
SUP_OUT = "تبلغ المسافة 109 متر تقريبا.\n\nتبلغ الكتلة 10<sup>6</sup> كغ تقريبا."
LIST_REF = "الشروط:\n\n1. تقديم الطلب\n2. سداد الرسوم\n3. استلام الموافقة\n"
LIST_OUT = "الشروط:\n\n1. تقديم الطلب 2. سداد الرسوم 3. استلام الموافقة\n"


def test_formatting_digit_set_change_is_free() -> None:
    assert score_formatting(SUP_REF, indian(SUP_REF)).score == 1.0
    assert score_formatting(LIST_REF, indian(LIST_REF)).score == 1.0


def test_formatting_exponent_glued_to_an_indian_digit_is_critical() -> None:
    arabic = score_formatting(SUP_REF, SUP_OUT)
    indian_digits = score_formatting(indian(SUP_REF), indian(SUP_OUT))
    assert arabic.score <= 0.9
    assert indian_digits.score == pytest.approx(arabic.score)


def test_formatting_list_numbered_in_indian_digits_is_a_list() -> None:
    arabic = score_formatting(LIST_REF, LIST_OUT)
    assert arabic.score < 1.0
    assert score_formatting(indian(LIST_REF), indian(LIST_OUT)).score == pytest.approx(arabic.score)
