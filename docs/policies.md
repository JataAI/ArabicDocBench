# Arabic evaluation policies

These are the Arabic evaluation policies of ArabicDocBench. Its scoring methodology is the one introduced by
[ParseBench 2](https://arxiv.org/abs/2604.08538), and the scorers it starts from were tuned on mostly
English documents. Run unchanged on Arabic, they charge a parser for things that are not reading errors: a
different digit set, a table written right to left, a tanween typed before its alef. Each of those costs the
same as a wrong word or a wrong number, so a parser that reads a page perfectly can score below one that
does not.

Every rule below removes one such charge. The principle is the same each time: **if two ways of writing
something are the same content, both sides are read through one normal form before anything is compared.**
The form is applied to the reference and to the output alike, so no parser is favoured and a real difference
is still caught.

ArabicDocBench has three scorers: text, formatting and tables. "All" in the table below means all three.

Naming used here: *Indian digits* are `٠١٢٣٤٥٦٧٨٩` and *Arabic digits* are `0123456789`.

## What is free now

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

### 1. Digits

**Before.** Only the text scorer read Indian digits as numbers. The table and formatting scorers did
not: a table whose values were in Indian digits was not recognised as holding numbers at all,
and a reference in one digit set never matched an output in the other.

**Now.** All three scorers read both sides through `fold_digits`: a decimal digit of any script reads as its
Arabic digit, and the Arabic separators `٫` and `٬` between digits read as `.` and `,`. Persian digits
(`۰۱۲۳`), which look the same as Indian ones and are mixed with them in many references, are covered by
the same rule.

**Why it is fairer.** The digit set is a property of the font and the keyboard, not of the reading. A
parser that outputs `1250` for a printed `١٢٥٠` has read the number. A changed digit is still an error
whichever set it is written in.

**Evidence.** On 34 small Arabic cases written for this, the unmodified
scorers gave the expected result on 19. With the digit and table-direction rules they give it on all 34,
and the English control cases did not move.

### 2. Table direction

**Before.** The table scorer finds row labels in the leading columns. An Arabic table has its labels on the
right, and a parser may write its columns in reading order (labels first) or as they sit on the page from
the left (labels last). Whichever the reference chose, the other was scored as a table with no labels and
its cells did not line up.

**Now.** The table is also read with its columns reversed, and the reading that finds the stronger label
structure is kept.

**Why it is fairer.** Both orders describe the same table. References disagree among themselves: in one
source, two pages of the same book used opposite orders.

**Evidence.** 216 real tables from our first dataset each score 100 against a copy of themselves with the
columns reversed. A table with two value columns swapped (a real error) is still charged.

### 3. Number pairs around a slash

**Before.** A citation printed as page-left, volume-right is typed `22/2` by a parser that follows the page
from the left and `2/22` by one that follows the reading order. The scorer counted the other order as a
wrong number, which is a critical error.

**Now.** In a text with Arabic letters, two whole numbers around one slash read the same in either order.
A date (`30/06/2022`, three numbers) is left alone, and a wrong number inside a pair is still critical.

**Why it is fairer.** We checked the printed pages: each parser was consistent with its own convention, and
the reference used both on the same page. Across the pages with such pairs, one parser had 12 of them
counted as reversed and another 30, each at ten points, for a convention.

**Side effect to know.** A fraction such as `3/4` written `4/3` also matches in Arabic text.

### 4. Four spelling conventions

Tanween position, tatweel, Persian kaf and yeh, and the dotless final yeh are the same word written by
another convention. Printed books use both forms, typists differ, and references mix them: seven of the
real pages we reviewed had Persian letters in an Arabic reference, and several had `في` where the page
prints `فى`.

**Before.** Each was a minor error at best. Tatweel inside a word could turn it into a different word for
the scorer, which is a major error.

**Now.** `fold_arabic_spelling` reads all of them as one form in all three scorers.

**Not included, on purpose.** A dropped or changed vowel mark is still a minor error, because on vocalised
text (Quran, hadith, poetry) the marks are content. A dropped hamza (`إلى` / `الى`) and ta marbuta written
as ha (`المدينة` / `المدينه`) are also still minor errors.

### 5. Text matching that does not swing on one word

This one is a repair, not a tolerance.

**Before.** When a word differed slightly from the reference, the text scorer could match it to another copy
of the same word elsewhere on the page. That stray link made it look as if sentences had been cut in two.
Arabic prose has few full stops, so one such "cut" could cover most of a page. Adding a single tanween to
one word took a real page from 20.9 to 0.

**Now.** A word replaced in place by another word is treated as a substitution and is not matched to a
distant copy. Distant matches count as content credit only, as the scorer's own notes describe them: they
neither cut a sentence nor decide where a neighbouring missing word should be.

**Evidence.** The same tanween now changes that page by nothing. Across 16 pairs of near-identical outputs
of one model for the same page, the average score gap fell from 6.1 points to 2.1, and the pages differing
by more than 10 points went from 4 to 1. All of the original test suite still passes.

## How pages are counted

These are rules of the benchmark around the scorers.

- **A failed page scores 0.** A page that raised an error, has no result, or came back as a success with no
  text gets 0 on every dimension it counts for. It is never dropped from an average.
- **Each page counts for the dimensions it was chosen for** (`scored_on` in its metadata). A page with a
  table counts for tables only: the text scorer reads table cells in the order written and does not have the
  column-order rule, so a correct table in the other order would be charged as swapped numbers. This follows
  ParseBench 2, which takes text from its text pages and tables from its table pages.
- **A dimension is the mean of its page classes.** A class is a kind of page: dense text, pages with
  figures, handwriting, full tables, tables with text. Each class is scored as the mean of its pages, and a
  dimension is the mean of its classes, so a class with many pages does not outweigh one with few. The public
  and private sets hold different numbers of pages per class, and this keeps their scores comparable. With
  page averages, a set with more handwriting would score lower on text for that reason alone.
- **Rendered pages are kept apart.** A page typeset by a script from its own reference text matches that
  reference by construction. Such pages measure resistance to noise and are never pooled with real pages.
- **Three dimensions, not six.** Text, formatting and tables. There are no Arabic charts, forms or boxes
  yet, so the overall score here is not comparable with the ParseBench 2 score.

## What is still an error

So that the tolerances above are not mistaken for leniency:

| Error | Severity |
|---|---|
| A wrong digit, in any digit set | critical |
| A number list written in reverse (`80, 70, 62` for `62, 70, 80`) | critical |
| A dropped passage, or text that is not on the page | critical |
| A wrong or missing word | major |
| Two value columns of a table swapped | major |
| A dropped vowel mark, a dropped hamza, ta marbuta as ha, a misspelling | minor |

## Known gaps

Not handled yet. Each one can still cost a correct parser points.

- **Arabic comma as a thousands separator** (`٢٠٠،٠٠٠`) is read as two numbers.
- **Negation in Arabic is not recognised.** The scorer treats a dropped or added English negator ("not",
  "no") as a critical error, because it reverses the meaning of the sentence. The Arabic negators (`لا`, `لم`,
  `لن`, `ليس`, `غير`, `ما`) are not in its list, so dropping one is charged as an ordinary missing word. In
  our test, losing "not" from an English sentence cost 16.5 points and losing `لا` from the same sentence in
  Arabic cost 5, the same as any other word. A parser that turns "the contractor is not responsible" into
  "the contractor is responsible" is undercharged in Arabic.
- **The percent sign `٪`,** Arabic antonyms, and one-letter prefixes attached to a word are not in the
  scorer's lists of meaning-changing tokens either, so a flipped meaning can be undercharged.
- **List markers in Arabic letters** (`أ-`, `ب-`) are not recognised as list items.
- **Text around a table** on a mixed page is not measured (see "How pages are counted").
- **A mark written over a letter by habit** (a fatha on every `س` in one handwriting source) is charged as
  a diacritic difference.
- **Dot leaders** in tables of contents are compared at their written length.
- **The text score has a cap** that reaches 0 after about ten critical or twenty major errors. Below that
  point two weak parsers look the same even when one reads more words correctly.

## Where the code is

| What | Where |
|---|---|
| Digit, pair-order and spelling folds | `src/arabicdocbench/evaluation/metrics/parse/digit_normalization.py` |
| Mirrored table reading | `table_next.py` (`mirror_grid`) |
| Text matching repair | `text_next.py` (`score_tokens`) |
| Counting rules and the command | `src/arabicdocbench/arabic_bench.py` (`bench`) |
| Tests | `tests/arabicdocbench/evaluation/metrics/parse/test_arabic_*.py`, `tests/arabicdocbench/test_arabic_bench.py` |
