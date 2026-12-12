"""Four Arabic spelling conventions are free in every scorer; a real diacritic or letter change is not."""

import pytest

from arabicdocbench.evaluation.metrics.parse.digit_normalization import fold_arabic_spelling
from arabicdocbench.evaluation.metrics.parse.formatting_v2 import score_formatting
from arabicdocbench.evaluation.metrics.parse.table_next import score_table_next
from arabicdocbench.evaluation.metrics.parse.text_next import score_text_next

SENTENCE = "وقد حقق الباحث في كتابه نتائج مهمة أيضًا وكان خصمًا عنيدًا في سورة المائدة حين زار المدينة وكتب إلى أهلها. "
TEXT = SENTENCE * 5
CONVENTIONS = {
    "tanween after the alef": {"أيضًا": "أيضاً", "خصمًا": "خصماً", "عنيدًا": "عنيداً"},
    "word stretched with tatweel": {"المائدة": "المــائدة", "المدينة": "المديـــنة"},
    "Persian kaf and yeh": {"كتابه": "کتابه", "وكان": "وکان", "في": "فی", "المدينة": "المدینة"},
    "final yeh without dots": {"في": "فى", "إلى": "إلي"},
}


def rewritten(text: str, changes: dict[str, str]) -> str:
    for old, new in changes.items():
        assert old in text
        text = text.replace(old, new)
    return text


@pytest.mark.parametrize("name", list(CONVENTIONS))
def test_convention_is_free_in_text_in_both_directions(name: str) -> None:
    other = rewritten(TEXT, CONVENTIONS[name])
    assert other != TEXT
    assert score_text_next(TEXT, other).score == pytest.approx(1.0)
    assert score_text_next(other, TEXT).score == pytest.approx(1.0)


@pytest.mark.parametrize("name", list(CONVENTIONS))
def test_convention_is_free_in_table_cells(name: str) -> None:
    words = sorted(CONVENTIONS[name])
    rows = "".join(f"<tr><td>{w}</td><td>{100 + n}</td></tr>" for n, w in enumerate(words * 3))
    table = f"<table><tr><th>الكلمة</th><th>العدد</th></tr>{rows}</table>"
    assert score_table_next(table, rewritten(table, CONVENTIONS[name])).score == pytest.approx(1.0)


def test_convention_is_free_in_formatting() -> None:
    reference = "## في سورة المائدة\n\nوكان **خصمًا** عنيدًا في المدينة.\n\n## إلى أهلها\n\nكتب **أيضًا** إليهم."
    output = (
        reference.replace("خصمًا", "خصماً").replace("أيضًا", "أيضاً").replace("المائدة", "المــائدة").replace("في", "فى")
    )
    assert score_formatting(reference, output).score == pytest.approx(1.0)


def test_a_dropped_vowel_mark_is_still_a_minor_error() -> None:
    reference = TEXT.replace("حقق", "حَقَّقَ")
    result = score_text_next(reference, TEXT)
    assert result.metadata()["events"]["minor"] >= 1
    assert result.score < 1.0


def test_a_changed_letter_is_still_an_error() -> None:
    assert score_text_next(TEXT, TEXT.replace("المائدة", "الفائدة", 1)).score < 1.0


@pytest.mark.parametrize(
    ("written", "read"),
    [
        ("خصمًا", "خصماً"),
        ("هدًى", "هديً"),
        ("المــائدة", "المائدة"),
        ("کارل بروکلمان", "كارل بروكلمان"),
        ("صحیح", "صحيح"),
        ("فى", "في"),
        ("report 2024", "report 2024"),
    ],
)
def test_fold_arabic_spelling(written: str, read: str) -> None:
    assert fold_arabic_spelling(written) == read
    assert fold_arabic_spelling(read) == read
