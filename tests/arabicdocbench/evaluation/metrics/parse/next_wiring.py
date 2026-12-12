"""Test helper: the text, formatting and table metrics of one document, as the bench command computes them."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from arabicdocbench.arabic_bench import document_metrics


class NextScorers:
    """Evaluator stand-in whose ``evaluate`` returns the document metrics."""

    def __init__(self, **_options: Any) -> None:
        pass

    def evaluate(self, inference_result: Any, test_case: Any) -> SimpleNamespace:
        return SimpleNamespace(metrics=document_metrics(inference_result.output, test_case))
