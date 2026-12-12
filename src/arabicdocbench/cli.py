"""Command-line interface for ArabicDocBench (``bench ...``)."""

import sys

import fire

from arabicdocbench import __version__
from arabicdocbench.arabic_bench import ArabicCLI


class BenchCLI(ArabicCLI):
    """ArabicDocBench: score document parsers on Arabic pages.

    bench add FOLDER --name NAME --dataset DIR      take one Markdown file per page from a folder, then score
    bench score NAME --dataset DIR                  score saved results again
    bench report --dataset DIR                      table of all scored runs
    bench version                                   print the installed version
    """

    def version(self) -> str:
        """Print the installed arabicdocbench version."""
        return __version__


def main() -> int:
    """Entry point of the ``bench`` command."""
    result = fire.Fire(BenchCLI())
    return result if isinstance(result, int) else 0


if __name__ == "__main__":
    sys.exit(main())
