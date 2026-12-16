# ArabicDocBench

[![License](https://img.shields.io/badge/License-Apache_2.0-green.svg)](LICENSE)

**ArabicDocBench** is a benchmark for document parsers on Arabic pages. It measures how well an OCR model, a
vision model or a parsing service turns a scanned or photographed Arabic page into Markdown: the text, the
formatting that carries meaning, and the tables.

It has three parts:

- **A leaderboard** of parsers scored on 209 real Arabic pages: printed books, pages with figures, handwriting
  and tables. 105 of the pages are public, so anyone can reproduce a score; 104 are private and scored only by
  us.
- **Arabic evaluation policies.** Rules that stop a parser from being charged for a writing convention (a digit
  set, a table written right to left, a tanween typed before its alef) while a real reading error still costs
  what it should.
- **A command** that scores a parser's output: a folder of Markdown, one file per page.

The scoring methodology is the one introduced by [ParseBench](https://arxiv.org/abs/2604.08538). We adopted it
and added the Arabic policies described [below](#arabic-evaluation-policies). See
[Methodology](#methodology) and [Acknowledgement](#acknowledgement).

## Leaderboard

<!-- LEADERBOARD:START -->
### Public set

Scores on the 105 public pages.

| Rank | Parser | Kind | Overall | Text | Formatting | Tables |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | Claude Opus 5.5 | Vision model | 82.7 | 65.4 | 93.1 | 89.8 |
| 2 | Gemini 4 Argon | Vision model | 82.6 | 71.4 | 93.0 | 83.4 |
| 3 | Muse Wonder 1.0 (minimal reasoning) | Vision model | 80.2 | 59.7 | 92.3 | 88.8 |
| 4 | Gemini 3.8 Flash (low reasoning) | Vision model | 78.5 | 62.9 | 91.0 | 81.8 |
| 5 | Gemini 3 Flash | Vision model | 77.9 | 62.9 | 89.9 | 80.9 |
| 6 | Claude Haiku 5.5 | Vision model | 75.5 | 52.9 | 92.0 | 81.7 |
| 7 | Mistral OCR 4.1 (annotations) | OCR model | 73.3 | 49.2 | 91.7 | 78.9 |
| 8 | Muse Spark 1.3 (minimal reasoning) | Vision model | 72.9 | 52.3 | 91.9 | 74.6 |
| 9 | Mistral OCR 4.1 | OCR model | 72.3 | 49.1 | 88.8 | 78.9 |
| 10 | GPT-6 Luna | Vision model | 70.2 | 38.4 | 92.5 | 79.8 |
| 11 | Qwen4 35B A3B | Vision model | 69.5 | 41.6 | 91.9 | 75.1 |
| 12 | GPT 5.6 Terra | Vision model | 67.1 | 36.9 | 89.9 | 74.5 |
| 13 | LightOnOCR-3 1B | OCR model | 66.3 | 37.9 | 90.2 | 70.8 |
| 14 | dots.mocr | OCR model | 66.0 | 45.2 | 87.1 | 65.6 |
| 15 | chandra-ocr-2 | OCR model | 61.8 | 36.1 | 83.5 | 65.7 |
| 16 | dots.ocr | OCR model | 61.3 | 41.9 | 87.0 | 55.1 |
| 17 | MonkeyOCRv2-B | OCR model | 56.7 | 37.6 | 77.0 | 55.5 |
| 18 | MonkeyOCRv2-S | OCR model | 56.3 | 36.3 | 76.2 | 56.5 |
| 19 | HunyuanOCR 1.5 | OCR model | 50.4 | 33.2 | 80.6 | 37.3 |
| 20 | Waraqa v1 | OCR model | 48.3 | 33.8 | 75.5 | 35.6 |
| 21 | PaddleOCR-VL 1.6 | OCR model | 42.9 | 21.6 | 77.4 | 29.8 |
| 22 | Nemotron 3.5 Parse | OCR model | 42.5 | 20.3 | 84.1 | 23.1 |
| 23 | Infinity-Parser2 Flash | OCR model | 42.3 | 13.6 | 84.3 | 28.9 |
| 24 | PaddleOCR-VL 1.5 | OCR model | 41.7 | 19.3 | 78.1 | 27.6 |
| 25 | MinerU 2.5 Pro | OCR model | 37.5 | 7.2 | 76.9 | 28.5 |
| 26 | TeleOCR | OCR model | 11.0 | 0.7 | 23.3 | 9.1 |

### Private set

Scores on the 104 private pages, for the models run on them so far.

| Rank | Parser | Kind | Overall | Text | Formatting | Tables |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | Qwen4 35B A3B | Vision model | 73.7 | 57.1 | 90.8 | 73.3 |
| 2 | dots.mocr | OCR model | 68.0 | 58.5 | 89.5 | 56.1 |
| 3 | chandra-ocr-2 | OCR model | 66.2 | 47.3 | 81.6 | 69.8 |
| 4 | dots.ocr | OCR model | 62.2 | 50.2 | 90.0 | 46.2 |
| 5 | LightOnOCR-3 1B | OCR model | 59.2 | 53.6 | 91.5 | 32.7 |
| 6 | MonkeyOCRv2-B | OCR model | 55.0 | 46.8 | 82.2 | 36.0 |
| 7 | HunyuanOCR 1.5 | OCR model | 54.5 | 45.4 | 87.4 | 30.8 |
| 8 | MonkeyOCRv2-S | OCR model | 49.4 | 42.9 | 73.0 | 32.1 |
| 9 | Waraqa v1 | OCR model | 49.0 | 39.0 | 75.5 | 32.6 |
| 10 | Nemotron 3.5 Parse | OCR model | 47.5 | 24.0 | 79.2 | 39.3 |
| 11 | PaddleOCR-VL 1.5 | OCR model | 45.4 | 31.8 | 74.7 | 29.7 |
| 12 | PaddleOCR-VL 1.6 | OCR model | 44.7 | 29.4 | 74.8 | 29.8 |
| 13 | Infinity-Parser2 Flash | OCR model | 40.6 | 25.0 | 67.5 | 29.4 |
| 14 | MinerU 2.5 Pro | OCR model | 39.2 | 13.4 | 79.5 | 24.8 |
| 15 | TeleOCR | OCR model | 13.7 | 0.0 | 24.0 | 16.9 |
<!-- LEADERBOARD:END -->

How to read the leaderboard:

- **Each score is an average of page classes, not of pages.** Text is the mean of three classes (dense
  text, pages with figures, handwriting), formatting of two (dense text, pages with figures) and tables of two
  (full tables, tables with text). Every class weighs the same however many pages it has.
- **Overall** covers all three tasks: it is the mean of the text, formatting and table scores. Read the three
  separately before ranking parsers that are within a few points of each other.
- **A page with no output counts as zero** for every dimension it is scored on.

## Methodology

The scoring follows ParseBench 2 ([paper](https://arxiv.org/abs/2604.08538)). What we took from it:

- **Deterministic, rule-based scoring.** No model judges the output. A parser's Markdown is compared with a
  reference Markdown of the same page.
- **Severity-aware page scores.** A page score is the lower of a content-recovery score and a severity cap, so
  recovering most of a page cannot hide a serious error such as a changed number or a dropped passage.
  Differences between formats that keep the same information cost nothing.
- **One score per dimension.** Each page counts only for the dimensions it was chosen for, and the dimensions
  are averaged without weights.

What is different here:

- **Class averages.** A dimension is the mean of its page classes, where ParseBench 2 combines its datasets
  with fixed weights.
- **Three dimensions, not six.** Text, formatting and tables. There are no Arabic charts, forms or layout boxes
  yet, so the overall score is not comparable with a ParseBench 2 score.
- **The Arabic evaluation policies** in the next section.

## Arabic evaluation policies

The scorers we started from were tuned on mostly English documents. Run unchanged on Arabic, they charge a
parser for things that are not reading errors, each at the price of a wrong word or a wrong number, so a
parser that reads a page perfectly can score below one that does not.

Every policy removes one such charge, and the principle is the same each time: **if two ways of writing
something are the same content, both sides are read through one normal form before anything is compared.** The
form is applied to the reference and to the output alike, so no parser is favoured and a real difference is
still caught.

There are three scorers: text, formatting and tables. "All" in the table below means all three.

Naming used here: *Indian digits* are `٠١٢٣٤٥٦٧٨٩` and *Arabic digits* are `0123456789`.

### What costs nothing

| Difference | Example | Scorers |
|---|---|---|
| Digit set | `١٢٥٠` = `1250` = `۱۲۵۰` | all |
| Arabic decimal and thousands separators | `١٢٬٣٤٥٫٦` = `12,345.6` | all |
| Hidden direction marks (LRM, RLM): invisible characters that keep numbers and brackets on the correct side in right-to-left text | `(2019)` with or without the marks | all |
| Column order of a table | labels in the first or the last column | tables |
| Order of a number pair around a slash | `٢/٢٢` = `22/2` | text |
| Tanween fath before or after its alef | `خصمًا` = `خصماً` | all |
| Tatweel: a stroke (ـ) added inside a word only to make it wider | `المــائدة` = `المائدة` | all |
| Persian kaf (ک) and yeh (ی) typed in place of the Arabic ك and ي, which look the same | `کارل` = `كارل`, `صحیح` = `صحيح` | all |
| Final yeh without its dots | `فى` = `في` | all |

We also repaired the text matcher. A word that differed slightly from the reference could be matched to another
copy of the same word elsewhere on the page, which made it look as if sentences had been cut in two. Arabic
prose has few full stops, so one such cut could cover most of a page: adding a single tanween to one word took
a real page from 20.9 to 0. The same change now moves that page by nothing.

### How pages are counted

- **A failed page scores 0.** A page that raised an error, has no result, or came back with no text gets 0 on
  every dimension it counts for. It is never dropped from an average.
- **Each page counts for the dimensions it was chosen for.** A page with a table counts for tables only, because
  the text scorer reads table cells in the order written and does not have the column-order policy.
- **Rendered pages are kept apart.** A page typeset by a script from its own reference text matches that
  reference by construction. Such pages measure resistance to noise and are never pooled with real pages.

### What is still an error

| Error | Severity |
|---|---|
| A wrong digit, in any digit set | critical |
| A number list written in reverse (`80, 70, 62` for `62, 70, 80`) | critical |
| A dropped passage, or text that is not on the page | critical |
| A wrong or missing word | major |
| Two value columns of a table swapped | major |
| A dropped vowel mark, a dropped hamza, ta marbuta as ha, a misspelling | minor |

The full account of each policy, with what the scorers did before, why the change is fairer, the evidence for
it and the gaps that remain, is in [docs/policies.md](docs/policies.md).

## Dataset

The dataset has 209 real pages in five classes, split into a public set and a private set.

| Class | Scored on | Public | Private |
|---|---|---:|---:|
| Dense text | text, formatting | 46 | 16 |
| Pages with figures | text, formatting | 24 | 8 |
| Handwriting | text | 13 | 40 |
| Full tables | tables | 11 | 36 |
| Tables with text | tables | 11 | 4 |
| **Total** | | **105** | **104** |

- **The public set** can be downloaded with its references, so a public score can be reproduced by anyone. Its
  pages come from published datasets whose ground truth was written or verified by people. The dataset card
  gives each page's source and licence.
- **The private set** is never published, and its pages and sources are not disclosed. A parser gets a private
  score when we run it on those pages ourselves, on our own machines, which requires its model weights (see
  [Submit a parser](#submit-a-parser)). The pages were chosen, and their references checked, the same
  way as the public ones.

The two sets do not have the same number of pages per class, because some sources do not allow republishing.
Scores are class averages for that reason (see [Leaderboard](#leaderboard)).

The table pages were chosen for variety: 14 have 100 cells or more, and 28 have merged cells. Where a
source wrote a table's columns left to right, as they sit on the page, the reference was rewritten in
right-to-left reading order (23 tables); the table policy scores either order the same.

Formatting is scored only on the pages whose reference has formatting to check, which is 66 of the 94 dense
text and figure pages.

A dataset is a folder of subsets. Each page is three files: `<subset>/<id>.<png|jpg|pdf>`, `<id>.md` (the
reference Markdown) and `<id>.test.json`. Any folder in this layout can be scored.

## Quick start

```bash
# From a checkout of this repository
uv sync
```

### Score a parser

This package does not call parsers. Run your parser on the dataset's pages yourself and write one Markdown
file per page, in the same folders as the dataset: `<class folder>/<page id>.md`.

```bash
uv run bench add ./my-parser-output --name my-parser --dataset ./dataset --out ./runs
```

It prints the score per class and the overall score, and writes `_score.json` and `_documents.csv` (one row
per page) to `./runs/<name>/<dataset name>/`. A page with no Markdown file is scored as a failed page.

```bash
# Score saved results again, for example after a scorer change
uv run bench score my-parser --dataset ./dataset --out ./runs

# A Markdown table of every scored run, best overall score first
uv run bench report --dataset ./dataset --out ./runs
```

## Submit a parser

Anyone can submit, as an individual or as an organisation.

- **Public score.** Run your parser on the public pages, score it with `bench add`, and open a pull request
  with the parser's information, its scores and the Markdown it wrote for each page. We score the outputs
  again and add the row to the leaderboard.
- **Private score, for models with weights only.** The private pages are never published and never leave our
  machines. To get a private score, give us the model weights with the inference code and settings, and we
  run the model on our own machines.
- **Closed models get no private score.** A model offered only through an API is listed with its public score
  alone. We do not run it on the private pages, because that would send them to an outside service.

The steps and the files a pull request needs are in [docs/submitting.md](docs/submitting.md).

## Acknowledgement

The scoring methodology, and the scorers our Arabic policies are built into, come from
[ParseBench](https://github.com/run-llama/ParseBench) by LlamaIndex, released under the Apache 2.0 license. If
you use ArabicDocBench, please cite their paper as well:

```bibtex
@misc{zhang2026parsebench,
  title={ParseBench: A Document Parsing Benchmark for AI Agents},
  author={Boyang Zhang and Sebastián G. Acosta and Preston Carlson and Sacha Bron and Pierre-Loïc Doulcet and Daniel B. Ospina and Simon Suo},
  year={2026},
  eprint={2604.08538},
  archivePrefix={arXiv},
  primaryClass={cs.CV},
  url={https://arxiv.org/abs/2604.08538},
}
```

## License

Apache 2.0. See [LICENSE](LICENSE).
