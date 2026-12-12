"""Score parsers on a page dataset with Markdown references (``bench ...``).

A dataset is a folder of subsets in the sidecar layout: ``<subset>/<id>.<png|jpg|pdf>``, ``<id>.md`` (the
reference Markdown) and ``<id>.test.json``. Three metadata keys of a case steer the scoring, all optional:

* ``scored_on``: the dimensions the page counts for, from ``text``, ``formatting`` and ``tables`` (default:
  every dimension that applies to its reference). A page with a table usually counts for tables only: the
  text scorer reads table cells in the order written and has no tolerance for the other column order.
* ``synthetic``: true for a page rendered from its own reference text. Such pages are a noise test and are
  never pooled with real pages.
* ``hard_set``: true for a hand-picked hard page.

A parser's output comes in as a folder with one Markdown file per page, ``<subset>/<id>.md``, written by
anything at all (``add``). This package does not call parsers.

A run lives in ``<out>/<name>/<dataset name>/``: ``<subset>/<id>.result.json`` (this package's result
format), ``<id>.error.json`` for a page that failed, and after scoring ``_score.json`` and ``_documents.csv``.

Scoring uses the three per-document scorers of this package (``document_metrics``). A dimension applies to a
page when it applies to the page's reference. A page that failed, came back empty or has no result gets 0
for every dimension it counts for: a failure is never dropped from a mean. A subset folder is a class of
page. A dimension score is the mean of its class scores, each the mean over the pages of that class that
count for the dimension, so the number of pages in a class does not change its weight. The overall score is
the mean of the three dimension scores. It is not the six-dimension
ParseBench score: there are no charts, boxes or forms.
"""

from __future__ import annotations

import csv
import json
import subprocess
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from arabicdocbench.evaluation.metrics.parse.formatting_v2 import FULL as FULL_SCOPE
from arabicdocbench.evaluation.metrics.parse.formatting_v2 import (
    decoration_reference,
    formatting_v2_applies,
    formatting_v2_metrics,
    rules_reference,
)
from arabicdocbench.evaluation.metrics.parse.table_next import table_next_metrics
from arabicdocbench.evaluation.metrics.parse.text_next import (
    output_hypothesis,
    reference_markdown,
    strip_sub_page_wrappers,
    text_next_applies,
    text_next_metrics,
)
from arabicdocbench.schemas.evaluation import MetricValue
from arabicdocbench.schemas.parse_output import ParseOutput
from arabicdocbench.schemas.pipeline_io import InferenceRequest, InferenceResult
from arabicdocbench.schemas.product import ProductType
from arabicdocbench.test_cases.loader import load_test_cases
from arabicdocbench.test_cases.schema import ParseTestCase

DIMENSIONS = {"text": "text_next", "formatting": "formatting_v2", "tables": "table_next"}
PAGE_SETS = ("real", "rendered", "hard", "all")
SCORE_FILE, DOCUMENTS_FILE = "_score{suffix}.json", "_documents{suffix}.csv"


def _names(value: Any) -> list[str]:
    """A list from a comma-separated string, a tuple or a list (the forms a command line gives)."""
    if value is None:
        return []
    items = value.split(",") if isinstance(value, str) else list(value)
    return [str(i).strip() for i in items if str(i).strip()]


def select_pages(
    dataset: Path, pages: str = "real", subsets: Any = None, limit: int | None = None
) -> list[ParseTestCase]:
    """The cases of ``dataset`` with a reference, filtered by page set and subset, at most ``limit`` per subset."""
    if pages not in PAGE_SETS:
        raise ValueError(f"pages must be one of {', '.join(PAGE_SETS)}")
    wanted = set(_names(subsets))
    cases = [
        c
        for c in load_test_cases(dataset, require_test_json=True)
        if isinstance(c, ParseTestCase) and c.expected_markdown and (not wanted or c.group in wanted)
    ]

    def meta(case: ParseTestCase, key: str) -> bool:
        return bool((case.metadata or {}).get(key))

    if pages in ("real", "hard"):
        cases = [c for c in cases if not meta(c, "synthetic")]
    elif pages == "rendered":
        cases = [c for c in cases if meta(c, "synthetic")]
    if pages == "hard":
        cases = [c for c in cases if meta(c, "hard_set")]
    taken: dict[str, int] = defaultdict(int)
    selected = []
    for case in sorted(cases, key=lambda c: c.test_id):
        if limit is None or taken[case.group] < limit:
            taken[case.group] += 1
            selected.append(case)
    return selected


def _target(run_dir: Path, case: ParseTestCase) -> Path:
    return run_dir / case.group / Path(case.test_id).name


def _result(case: ParseTestCase, name: str, markdown: str, raw: dict[str, Any], seconds: float = 0) -> InferenceResult:
    now = datetime.now()
    request = InferenceRequest(
        example_id=case.test_id, source_file_path=str(case.file_path), product_type=ProductType.PARSE
    )
    return InferenceResult(
        request=request,
        pipeline_name=name,
        product_type=ProductType.PARSE,
        raw_output=raw,
        output=ParseOutput(example_id=case.test_id, pipeline_name=name, markdown=markdown),
        started_at=now,
        completed_at=now,
        latency_in_ms=int(1000 * seconds),
    )


def _markdown(result: InferenceResult) -> str:
    output = result.output
    return (output.markdown or "") if isinstance(output, ParseOutput) else ""


def _write_error(target: Path, case: ParseTestCase, error: str) -> None:
    target.with_suffix(".error.json").write_text(
        json.dumps({"test_id": case.test_id, "error": error}, ensure_ascii=False, indent=1), encoding="utf-8"
    )


# ----------------------------------------------------------------------------------------------- getting output in


def add_markdown(folder: Path, name: str, dataset: Path, out: Path) -> Path:
    """Save a folder of Markdown outputs (``<subset>/<id>.md``) as a run; returns the run folder.

    For any parser, in any language. A page of a subset present in ``folder`` that has no Markdown file is
    recorded as failed. An optional ``_run.json`` in the folder is kept with each result: its ``pages``
    entry may give ``{"<subset>/<id>": {"seconds": ...}}`` or ``{"error": ...}`` per page.
    """
    info_path = folder / "_run.json"
    info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {}
    notes = info.get("pages", {})
    run_dir = out / name / dataset.resolve().name
    added = missing = 0
    for case in select_pages(dataset, "all"):
        page = Path(case.test_id).name
        source = folder / case.group / f"{page}.md"
        target = _target(run_dir, case)
        note = notes.get(f"{case.group}/{page}", {})
        if source.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            raw = {"added_from": str(source), "run": {k: v for k, v in info.items() if k != "pages"}}
            result = _result(case, name, source.read_text(encoding="utf-8"), raw, float(note.get("seconds", 0)))
            target.with_suffix(".result.json").write_text(result.model_dump_json(), encoding="utf-8")
            target.with_suffix(".error.json").unlink(missing_ok=True)
            added += 1
        elif (folder / case.group).is_dir():
            target.parent.mkdir(parents=True, exist_ok=True)
            _write_error(target, case, str(note.get("error") or "no Markdown file for this page"))
            missing += 1
    print(f"{run_dir}: {added} pages added, {missing} without output")
    return run_dir


# ------------------------------------------------------------------------------------------------------- scoring


def document_metrics(output: ParseOutput, case: ParseTestCase) -> list[MetricValue]:
    """The text, formatting and table metrics of one page: each scorer runs when it applies to the reference."""
    rules = list(case.test_rules or [])
    metadata = case.metadata if isinstance(case.metadata, dict) else {}
    sub_page_handling = metadata.get("sub_page_handling")
    if sub_page_handling not in (None, "transparent-v1"):
        raise ValueError(f"Unsupported sub_page_handling: {sub_page_handling!r}")
    transparent = sub_page_handling == "transparent-v1"
    metrics: list[MetricValue] = []

    reference = reference_markdown(case.expected_markdown, rules)
    if reference is not None and transparent:
        reference = strip_sub_page_wrappers(reference)
    if reference is not None and text_next_applies(reference, rules, metadata):
        metrics.extend(text_next_metrics(reference, output, transparent_sub_pages=transparent))

    # A full-page decoration inventory takes precedence over the reference Markdown and the rules.
    decorations = decoration_reference(metadata)
    fmt_ref = None if reference else rules_reference(rules)
    if reference and text_next_applies(reference, rules, metadata):
        fmt_ref = (reference, FULL_SCOPE) if formatting_v2_applies(reference) else None
    neutral: list[str] = []
    if decorations is not None:
        fmt_ref, neutral = (decorations[0], decorations[1]), decorations[2]
    if fmt_ref is not None:
        fmt_reference, hypothesis = fmt_ref[0], output_hypothesis(output)
        if transparent:
            fmt_reference = strip_sub_page_wrappers(fmt_reference)
            hypothesis = strip_sub_page_wrappers(hypothesis)
        metrics.extend(formatting_v2_metrics(fmt_reference, hypothesis, fmt_ref[1], neutral))

    metrics.extend(
        table_next_metrics(
            case.expected_markdown,
            output.markdown,
            max_top_title_rows=case.max_top_title_rows,
            allow_splitting_ambiguous_merged_tables=case.allow_splitting_ambiguous_merged_tables,
            trm_unsupported=case.trm_unsupported,
            allow_merged_sub_rows=case.allow_merged_sub_rows,
        )
    )
    return metrics


def _document_scores(result: InferenceResult, case: ParseTestCase) -> dict[str, float]:
    if not isinstance(result.output, ParseOutput):
        return {}
    wanted = set(DIMENSIONS.values())
    return {m.metric_name: float(m.value) for m in document_metrics(result.output, case) if m.metric_name in wanted}


def counts_for(case: ParseTestCase) -> tuple[str, ...]:
    """The dimensions a page counts for: its ``scored_on`` metadata, else all of them."""
    listed = _names((case.metadata or {}).get("scored_on"))
    unknown = [d for d in listed if d not in DIMENSIONS]
    if unknown:
        raise ValueError(f"{case.test_id}: scored_on names unknown dimensions {unknown}")
    return tuple(listed) or tuple(DIMENSIONS)


def _why_empty(raw_output: dict[str, Any]) -> str:
    """Why a page has no text: the reason its run gave (``error`` in ``_run.json``), when it gave one."""
    reason = raw_output.get("error")
    return str(reason) if reason else "no text returned"


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def score_run(
    name: str, dataset: Path, out: Path, pages: str = "real", subsets: Any = None, limit: int | None = None
) -> dict[str, Any]:
    """Score the saved results of a run and write ``_score.json`` and ``_documents.csv``; returns the report."""
    run_dir = out / name / dataset.resolve().name
    selected = select_pages(dataset, pages, subsets, limit)
    if not selected:
        raise ValueError(f"No scored pages under {dataset} for pages={pages!r}")
    rows: list[dict[str, Any]] = []
    for case in selected:
        applies = set(_document_scores(_result(case, name, case.expected_markdown or "", {}), case))
        counted = [DIMENSIONS[d] for d in counts_for(case) if DIMENSIONS[d] in applies]
        target = _target(run_dir, case)
        result_path, error_path = target.with_suffix(".result.json"), target.with_suffix(".error.json")
        scores: dict[str, float] = {}
        status, seconds, error = "missing", None, ""
        if result_path.exists():
            result = InferenceResult.model_validate_json(result_path.read_text(encoding="utf-8"))
            scores, status, seconds = _document_scores(result, case), "parsed", result.latency_in_ms / 1000
            if not _markdown(result).strip():  # a success answer with no text is a failed page
                status, error = "empty", _why_empty(result.raw_output)
        elif error_path.exists():
            status, error = "failed", json.loads(error_path.read_text(encoding="utf-8"))["error"]
        row = {"test_id": case.test_id, "subset": case.group, "status": status, "seconds": seconds, "error": error}
        rows.append({**row, **{m: scores.get(m, 0.0) for m in counted}})

    def summary(part: list[dict[str, Any]]) -> dict[str, Any]:
        means = {d: _mean([r[m] for r in part if m in r]) for d, m in DIMENSIONS.items()}
        return {
            "pages": len(part),
            "failed_or_missing": sum(r["status"] != "parsed" for r in part),
            **{d: None if v is None else round(v, 4) for d, v in means.items()},
            **{f"{d}_pages": sum(m in r for r in part) for d, m in DIMENSIONS.items()},
            "mean_seconds": _mean([r["seconds"] for r in part if r["seconds"] is not None]),
        }

    subsets_seen = list(dict.fromkeys(r["subset"] for r in rows))
    by_subset = {s: summary([r for r in rows if r["subset"] == s]) for s in subsets_seen}
    overall = summary(rows)
    for d in DIMENSIONS:  # a dimension is the mean of its classes, so a large class does not outweigh a small one
        classes = [by_subset[s][d] for s in subsets_seen if by_subset[s][d] is not None]
        overall[d] = round(sum(classes) / len(classes), 4) if classes else None
        overall[f"{d}_classes"] = len(classes)
    present = [overall[d] for d in DIMENSIONS if overall[d] is not None]
    overall["overall_score"] = round(sum(present) / len(present), 4) if len(present) == len(DIMENSIONS) else None
    if pages == "all":  # real and rendered pages are never pooled into one score
        overall = {**overall, **dict.fromkeys(DIMENSIONS), "overall_score": None}
    commit = ""
    try:
        here = Path(__file__).parent
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=here, capture_output=True, text=True, check=False
        ).stdout.strip()
    except OSError:
        pass
    report = {
        "name": name,
        "dataset": dataset.resolve().name,
        "pages_set": pages,
        "limit_per_subset": limit,
        "scored_at": datetime.now().isoformat(timespec="seconds"),
        "scorer_commit": commit,
        "overall": overall,
        "subsets": by_subset,
    }
    run_dir.mkdir(parents=True, exist_ok=True)
    suffix = "" if pages == "real" else f"_{pages}"
    (run_dir / SCORE_FILE.format(suffix=suffix)).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with (run_dir / DOCUMENTS_FILE.format(suffix=suffix)).open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["test_id", "subset", "status", "seconds", *DIMENSIONS.values(), "error"],
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(rows)
    return report


def _show(value: float | None) -> str:
    return "    -" if value is None else f"{100 * value:5.1f}"


def format_report(report: dict[str, Any]) -> str:
    lines = [f"{'subset':<26}{'pages':>6}{'failed':>7}{'text':>7}{'format':>7}{'tables':>7}"]
    for subset, s in [*report["subsets"].items(), ("ALL", report["overall"])]:
        lines.append(
            f"{subset:<26}{s['pages']:>6}{s['failed_or_missing']:>7}"
            f"{_show(s['text']):>7}{_show(s['formatting']):>7}{_show(s['tables']):>7}"
        )
    lines.append(f"\nOverall score: {_show(report['overall']['overall_score']).strip()}")
    return "\n".join(lines)


def results_table(out: Path, dataset: Path, pages: str = "real") -> str:
    """A Markdown table of every scored run of ``dataset`` under ``out``, best overall score first."""
    suffix = "" if pages == "real" else f"_{pages}"
    reports = []
    for path in sorted(out.glob(f"*/{dataset.resolve().name}/{SCORE_FILE.format(suffix=suffix)}")):
        reports.append(json.loads(path.read_text(encoding="utf-8")))
    reports.sort(key=lambda r: -(r["overall"]["overall_score"] or -1))
    columns = ["Run", "Overall", "Text", "Formatting", "Tables", "Pages", "Failed", "s/page", "Scored"]
    head = "| " + " | ".join(columns) + " |\n|" + "---|" * len(columns)
    rows = []
    for r in reports:
        o = r["overall"]
        seconds = "-" if o["mean_seconds"] is None else f"{o['mean_seconds']:.1f}"
        cells = [r["name"], *(_show(o[k]).strip() for k in ("overall_score", "text", "formatting", "tables"))]
        cells += [str(o["pages"]), str(o["failed_or_missing"]), seconds, r["scored_at"][:10]]
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join([head, *rows])


# ---------------------------------------------------------------------------------------------------- command line


class ArabicCLI:
    """Score parsers on a page dataset with Markdown references.

    bench add FOLDER --name NAME --dataset DIR   take one Markdown file per page from a folder, then score
    bench score NAME --dataset DIR               score saved results again
    bench report --dataset DIR                   table of all scored runs
    """

    def add(self, folder: str, name: str, dataset: str, out: str = "./arabic-runs", pages: str = "real") -> None:
        """Take a parser's output from a folder with one Markdown file per page (<subset>/<id>.md) and score it."""
        add_markdown(Path(folder), name, Path(dataset), Path(out))
        self.score(name, dataset, out, pages)

    def score(
        self,
        name: str,
        dataset: str,
        out: str = "./arabic-runs",
        pages: str = "real",
        subsets: Any = None,
        limit: int | None = None,
    ) -> None:
        """Score the saved results of a run."""
        report = score_run(name, Path(dataset), Path(out), pages, subsets, limit)
        print(f"\n{name}: {report['overall']['pages']} pages ({pages}) of {report['dataset']}")
        print(format_report(report))

    def report(self, dataset: str, out: str = "./arabic-runs", pages: str = "real") -> None:
        """Print a Markdown table of every scored run of a dataset."""
        print(results_table(Path(out), Path(dataset), pages))
