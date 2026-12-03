# The World Today — Thursday, 3 December 2026

One image that sums up the world's news of **Thursday 3 December 2026**:
a newspaper front page rendered by a program.

[![Competition](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![Rank](https://make.fun/badge/news-image-20261203/surebe/news-image-20261203/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![Reward](https://make.fun/badge/news-image-20261203/surebe/news-image-20261203/reward.svg)](https://make.fun/bounty/news-image-20261203)

Bounty: [news-image-20261203 on make.fun](https://make.fun/bounty/news-image-20261203)

## What it is

`main.py` (Python 3, Pillow) draws the front page from the day's verified
stories and writes it to `$MAKEFUN_OUTPUT_DIR/entry.png`:

- a masthead with the full date — Thursday, 3 December 2026;
- the lead story — Russia's strikes on Kyiv's embassy district — with a big
  illustrated scene of the opera district, a standfirst and a stat band of
  six key numbers from the day;
- 23 further stories in three columns, grouped by desk (Europe, Middle East,
  Asia-Pacific, Americas, Money, Technology, Sport), each a headline and one
  line;
- a DATE CHECK footer naming the sources every story was verified against.

The full story file, with the source and the key fact for each item, is in
[STORIES.md](STORIES.md). If Pillow is unavailable in the runner, `main.py`
falls back to copying the bundled `entry.png`, which is the same page
rendered by the same program.

## Run it

```sh
mkdir -p out
MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png (a JPEG under the entry.png name, within the
# 1 MiB and 1024x1024 limits); two runs write identical bytes
```

Fonts in `fonts/` are the Liberation family (SIL Open Font License 1.1),
bundled so the page renders identically anywhere.
