# Changelog

## 0.1.0

First release of ArabicDocBench.

- Arabic evaluation policies: digit sets, Arabic number separators, direction marks, table column order,
  number pairs around a slash, four spelling conventions and a text matcher that does not swing on one word.
  See [docs/policies.md](docs/policies.md).
- The `bench` command: `add`, `score` and `report`. It scores a folder of Markdown, one file per page, against
  a page dataset with Markdown references. It does not call parsers.
- A failed or empty page scores 0 on every dimension it counts for.
- A dimension score is the mean of its page classes, so the public and private sets stay comparable.

The scoring methodology and the scorers come from ParseBench 2.1.3 (see [NOTICE](NOTICE)).
