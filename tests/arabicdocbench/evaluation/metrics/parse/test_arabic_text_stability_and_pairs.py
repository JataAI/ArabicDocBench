"""Arabic text scoring: a one-word change costs one small error, and a volume/page pair matches in either order."""

import pytest

from arabicdocbench.evaluation.metrics.parse.digit_normalization import fold_digits, fold_number_pair_order
from arabicdocbench.evaluation.metrics.parse.text_next import score_text_next

# Two paragraphs; the output writes them in the other order, as an OCR that reads the left column first does.
RIGHT = (
    "وقد حقق لاعبو المنتخب أيضا العديد من النتائج والإنجازات في البطولات الإقليمية والدولية خلال السنوات الماضية "
    "وكانت المشاركة الأولى في دورة الألعاب التي أقيمت في العاصمة وشارك فيها عدد كبير من اللاعبين والمدربين. "
)
LEFT = (
    "هدفت الدراسة إلى توثيق أسماء وأعداد اللاعبين والمدربين المشاركين في الألعاب وتحليل النتائج المتحققة لهم "
    "واعتمدت الباحثة أيضاً المنهج التاريخي لملاءمته طبيعة المشكلة المدروسة وأهداف البحث والتساؤلات المطروحة فيه. "
)
REFERENCE = RIGHT * 2 + "\n\n" + LEFT * 2
OUTPUT = LEFT * 2 + "\n\n" + RIGHT * 2


def events(reference: str, output: str) -> dict[str, int]:
    return dict(score_text_next(reference, output).metadata()["events"])


def test_one_tanween_costs_one_minor_error_when_the_page_holds_the_other_spelling_elsewhere() -> None:
    """Before the fix this page went from 94 to 83: the word was linked to the copy of itself that another
    accent error had left unmatched in the other paragraph, two sentences were counted as cut, and both
    accent errors went uncharged."""
    # the output already writes one أيضاً of the second paragraph without its tanween
    base = OUTPUT.replace("الباحثة أيضاً المنهج", "الباحثة أيضا المنهج", 1)
    changed = base.replace("المنتخب أيضا العديد", "المنتخب أيضاً العديد", 1)
    before, after = score_text_next(REFERENCE, base), score_text_next(REFERENCE, changed)
    e0, e1 = events(REFERENCE, base), events(REFERENCE, changed)
    assert (e1["critical"], e1["major"], e1["broken"]) == (e0["critical"], e0["major"], e0["broken"])
    assert (e0["minor"], e1["minor"]) == (1, 2)
    assert before.score - after.score == pytest.approx(0.01, abs=0.002)
    kinds = after.metadata()["event_kinds"]
    assert kinds.get("accent only") == 2 and "sentences cut" not in kinds


def test_one_misspelled_word_is_a_spelling_error_not_an_omission_plus_an_insertion() -> None:
    changed = OUTPUT.replace("المنتخب أيضا العديد", "المنتخب ايظا العديد", 1)
    kinds = score_text_next(REFERENCE, changed).metadata()["event_kinds"]
    assert "omitted" not in kinds and "inserted words" not in kinds
    assert events(REFERENCE, changed)["broken"] == events(REFERENCE, OUTPUT)["broken"]


def test_a_dropped_word_is_still_an_omission() -> None:
    changed = OUTPUT.replace("المنتخب أيضا العديد", "المنتخب العديد", 1)
    assert score_text_next(REFERENCE, changed).metadata()["event_kinds"].get("omitted") == 1


CITATIONS = (
    "عطاء بن السائب أبو محمد الثقفي الكوفي صدوق اختلط من الخامسة مات سنة ست وثلاثين ومائة «التقريب» ({a}). "
    "عطاء بن خباب المكي ترجم له ابن أبي حاتم ولم يذكر فيه جرحا ولا تعديلا «الجرح» ({b}). "
)


@pytest.mark.parametrize(
    "written",
    [("٢٢/٢", "٣٣١/٦"), ("22/2", "331/6"), ("٢/ ٢٢", "٦ / ٣٣١"), ("2/22", "6/331")],
)
def test_volume_page_pair_matches_in_either_order_and_digit_set(written: tuple[str, str]) -> None:
    reference = CITATIONS.format(a="٢/ ٢٢", b="٣٣١/٦") * 3
    result = score_text_next(reference, CITATIONS.format(a=written[0], b=written[1]) * 3)
    assert result.score == pytest.approx(1.0)


def test_a_wrong_number_in_a_pair_is_still_critical() -> None:
    reference = CITATIONS.format(a="٢/٢٢", b="٣٣١/٦") * 3
    result = score_text_next(
        reference, (CITATIONS.format(a="٢/٢٧", b="٣٣١/٦") + CITATIONS.format(a="٢/٢٢", b="٣٣١/٦") * 2)
    )
    assert result.metadata()["events"]["critical"] >= 1
    assert result.score <= 0.90


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("«التقريب» (22/2)", "«التقريب» (2/22)"),
        ("«التقريب» (2/ 22)", "«التقريب» (2/22)"),
        ("صدر في 30/06/2022 م", "صدر في 30/06/2022 م"),  # a date is a chain of three, not a pair
        ("السعر 1,250/3 او 2.5/4", "السعر 1,250/3 او 2.5/4"),  # not whole numbers
        ("see 22/2 only", "see 22/2 only"),  # no Arabic letters: untouched
    ],
)
def test_fold_number_pair_order(text: str, expected: str) -> None:
    assert fold_number_pair_order(fold_digits(text)) == expected
    assert fold_number_pair_order(expected) == expected
