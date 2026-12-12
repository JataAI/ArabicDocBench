"""The bench command: page selection, adding Markdown, failure accounting and what each page counts for."""

import json
from pathlib import Path
from typing import Any

import pytest

from arabicdocbench import arabic_bench as ab

PARAGRAPH = "وقد حقق الباحث في كتابه نتائج مهمة وكان خصما عنيدا في المدينة حين زارها وكتب إلى أهلها رسالة طويلة. "
TEXT = "## الفصل الأول\n\n" + PARAGRAPH * 4 + "\n\n## الفصل الثاني\n\n" + PARAGRAPH * 3 + "\n"
ROWS = "".join(f"<tr><td>البند {n}</td><td>{100 + n}</td><td>{200 + n}</td></tr>" for n in range(6))
TABLE = f"<table><tr><th>البند</th><th>الأول</th><th>الثاني</th></tr>{ROWS}</table>\n"
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360606060000000050001a5f645400000000049454e44ae426082"
)


def case(root: Path, subset: str, name: str, reference: str, **metadata: Any) -> None:
    folder = root / subset
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.png").write_bytes(PNG)
    (folder / f"{name}.md").write_text(reference, encoding="utf-8")
    test = {"test_rules": [], "tags": [], "metadata": {"scoring": "next", **metadata}}
    (folder / f"{name}.test.json").write_text(json.dumps(test), encoding="utf-8")


@pytest.fixture
def dataset(tmp_path: Path) -> Path:
    root = tmp_path / "pages"
    for n in range(3):
        case(root, "text", f"t{n}", TEXT, scored_on=["text", "formatting"], hard_set=n == 0)
    for n in range(2):
        case(root, "tables", f"b{n}", TEXT + "\n" + TABLE, scored_on=["tables"])
    case(root, "rendered_text", "r0", TEXT, scored_on=["text", "formatting"], synthetic=True)
    return root


def outputs(dataset: Path, folder: Path, changes: dict[str, str | None] | None = None) -> Path:
    """A folder of Markdown outputs echoing every reference, except the pages in ``changes`` (None: no file)."""
    for reference in dataset.glob("*/*.md"):
        key = f"{reference.parent.name}/{reference.stem}"
        text = (changes or {}).get(key, reference.read_text(encoding="utf-8"))
        if text is not None:
            target = folder / reference.parent.name / reference.name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
    return folder


def test_page_sets_keep_real_and_rendered_pages_apart(dataset: Path) -> None:
    ids = {name: {c.test_id for c in ab.select_pages(dataset, name)} for name in ab.PAGE_SETS}
    assert ids["rendered"] == {"rendered_text/r0"}
    assert ids["real"] == {"text/t0", "text/t1", "text/t2", "tables/b0", "tables/b1"}
    assert ids["hard"] == {"text/t0"}
    assert ids["all"] == ids["real"] | ids["rendered"]
    assert [c.test_id for c in ab.select_pages(dataset, "real", subsets="text", limit=2)] == ["text/t0", "text/t1"]


def test_a_folder_of_perfect_markdown_scores_100(dataset: Path, tmp_path: Path) -> None:
    ab.add_markdown(outputs(dataset, tmp_path / "md"), "echo", dataset, tmp_path / "runs")
    report = ab.score_run("echo", dataset, tmp_path / "runs")
    overall = report["overall"]
    assert (overall["text"], overall["formatting"], overall["tables"], overall["overall_score"]) == (1, 1, 1, 1)
    assert (overall["pages"], overall["failed_or_missing"]) == (5, 0)
    assert (overall["text_pages"], overall["tables_pages"]) == (3, 2)  # table pages do not count for text
    assert (tmp_path / "runs/echo/pages/_score.json").exists() and (
        tmp_path / "runs/echo/pages/_documents.csv"
    ).exists()


def test_a_page_without_output_and_an_empty_page_both_count_as_failed_zeros(dataset: Path, tmp_path: Path) -> None:
    folder = outputs(dataset, tmp_path / "md", {"text/t1": None, "text/t2": "  \n"})
    ab.add_markdown(folder, "gaps", dataset, tmp_path / "runs")
    report = ab.score_run("gaps", dataset, tmp_path / "runs")
    assert report["overall"]["failed_or_missing"] == 2
    assert report["overall"]["text"] == pytest.approx(1 / 3, abs=1e-4)
    rows = (tmp_path / "runs/gaps/pages/_documents.csv").read_text(encoding="utf-8")
    assert "text/t1,text,failed" in rows and "text/t2,text,empty" in rows


def test_a_dimension_is_the_mean_of_its_classes_not_of_its_pages(dataset: Path, tmp_path: Path) -> None:
    case(dataset, "notes", "n0", TEXT, scored_on=["text"])  # a second text class with a single page
    ab.add_markdown(outputs(dataset, tmp_path / "md", {"notes/n0": None}), "mix", dataset, tmp_path / "runs")
    report = ab.score_run("mix", dataset, tmp_path / "runs")
    assert (report["subsets"]["text"]["text"], report["subsets"]["notes"]["text"]) == (1, 0)
    assert report["overall"]["text"] == 0.5  # two classes weigh the same; over the four pages it would be 0.75
    assert (report["overall"]["text_classes"], report["overall"]["text_pages"]) == (2, 4)


def test_text_errors_on_a_table_page_do_not_touch_the_text_score(dataset: Path, tmp_path: Path) -> None:
    garbled = TEXT.replace("الباحث", "الناحت").replace("المدينة", "المدنية") + "\n" + TABLE
    ab.add_markdown(outputs(dataset, tmp_path / "md", {"tables/b0": garbled}), "tab", dataset, tmp_path / "runs")
    overall = ab.score_run("tab", dataset, tmp_path / "runs")["overall"]
    assert (overall["text"], overall["tables"]) == (1, 1)


def test_scoring_every_page_together_gives_no_pooled_score(dataset: Path, tmp_path: Path) -> None:
    ab.add_markdown(outputs(dataset, tmp_path / "md"), "echo", dataset, tmp_path / "runs")
    report = ab.score_run("echo", dataset, tmp_path / "runs", pages="all")
    assert report["overall"]["overall_score"] is None and report["overall"]["text"] is None
    assert report["subsets"]["rendered_text"]["text"] == 1
    assert (tmp_path / "runs/echo/pages/_score_all.json").exists()


def test_an_unknown_dimension_in_scored_on_is_an_error(dataset: Path, tmp_path: Path) -> None:
    case(dataset, "text", "bad", TEXT, scored_on=["charts"])
    ab.add_markdown(outputs(dataset, tmp_path / "md"), "echo", dataset, tmp_path / "runs")
    with pytest.raises(ValueError, match="scored_on"):
        ab.score_run("echo", dataset, tmp_path / "runs")


def test_results_table_lists_runs_best_first(dataset: Path, tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    ab.add_markdown(outputs(dataset, tmp_path / "good"), "good", dataset, runs)
    ab.add_markdown(outputs(dataset, tmp_path / "bad", {"text/t0": None, "tables/b0": None}), "bad", dataset, runs)
    for name in ("bad", "good"):
        ab.score_run(name, dataset, runs)
    lines = ab.results_table(runs, dataset).splitlines()
    assert [line.split("|")[1].strip() for line in lines[2:]] == ["good", "bad"]
