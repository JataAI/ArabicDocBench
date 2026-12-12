# Submitting a parser

A parser can have two scores on the leaderboard: one on the public pages and one on the private pages. Anyone
can submit, as an individual or as an organisation.

## Public score: open a pull request

You run your parser on the public pages yourself and send us the results.

1. Download the public set.
2. Run your parser on every page and write one Markdown file per page, in the same folders as the dataset:
   `<class folder>/<page id>.md`.
3. Score it:

   ```bash
   bench add ./my-parser-output --name my-parser --dataset ./dataset --out ./runs
   ```

4. Open a pull request that adds one folder, `submissions/<parser name>/`, with:

   | File | What it holds |
   |---|---|
   | `model.json` | The information about the parser (see below) |
   | `outputs/<class folder>/<page id>.md` | The Markdown your parser wrote for every public page |
   | `_score.json` | The score file `bench add` wrote |
   | `_documents.csv` | The per-page scores `bench add` wrote |

We score the outputs again with the current scorers before adding the row. If our scores differ from yours, we
say so in the pull request. A page with no Markdown file counts as zero.

### model.json

```json
{
  "name": "My Parser 1.0",
  "organisation": "Who made it",
  "kind": "OCR model | vision model | parsing service | pipeline",
  "link": "https://...",
  "weights": "open | closed",
  "how_it_was_run": "Model version, prompt, settings, and the date of the run",
  "runs": 1,
  "trained_on_source_datasets": "Say whether the model was trained on any of the public set's source datasets (named on its dataset card), or that you do not know",
  "seconds_per_page": 0,
  "cost_per_page_usd": 0
}
```

Leave `seconds_per_page` and `cost_per_page_usd` out if you did not measure them.

## Private score

The private pages are never published, so you cannot run them yourself. We run your parser on them.

### Models with weights

To get a private score you must give us the model weights, with the inference code and the settings needed to
reproduce your public run. Open an issue with:

- a link to the weights and the inference code;
- the hardware the model needs;
- the pull request or leaderboard row of your public submission.

We run the model on our own machines, on the private pages, and add the private score to your row. We do not
share the private pages or the model's outputs on them.

### Closed models

A model offered only through an API cannot get a private score. Running it would mean sending the private
pages to an outside service, and we never do that: it is what keeps the private pages private. A closed model
is listed with its public score only.

The same holds for a model whose weights could be provided but are not.

## Rules

- **One parser, one row.** A new version is a new submission.
- **No tuning on the benchmark.** Do not train on the public pages or adjust a prompt page by page.
- **Say what the model has seen.** The pages come from public datasets. A model trained on them is still
  listed, with a note.
- **Reported as run.** We list the settings you give in `model.json` beside the row.
