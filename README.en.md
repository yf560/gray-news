[한국어](README.md) · **English**

# GRAY (Redesign planned) · News perspective comparison

**Can we see the world through a single article?**

![Article input, issue selection and expanded source notes](docs/showcase/flow-en.png)

A news photo shows foreign-brand ski equipment in North Korea. Does that mean the manufacturer sold it directly to North Korea? The photo can show where the equipment was used. Establishing how it got there takes more evidence.

GRAY starts with one article and searches for other perspectives on each issue. Expand a claim to see who said what, read the quotation and follow the source.

*The screenshots use a manually written MBN example. The evaluation below covers separate model runs.*

## What changed between runs

Of seven saved jobs, four completed and three failed. The completed runs cover three distinct article URLs. Two runs on the same renewable energy article returned different coverage, with one supported position per issue in one run and two in the other.

All 17 quotations matched collected text, but six matched search summaries. A text match alone cannot establish the original speaker or context. Six of eight issues had two or more sourced positions.

[Saved results](docs/saved-results.md) · [Offline checks](docs/offline-checks.md) · [Evaluation criteria](docs/analysis-evaluation.md)

## How it works

K-EXAONE 2.5 identifies up to two issues. Tavily performs up to eight advanced searches per background job. Python checks quotes against collected documents and a model reviews their relevance. SQLite checkpoints support recovery.

[Architecture](docs/architecture/gray-harness.svg) · [Analysis](harness.py) · [Job storage](job_store.py) · [UI](index.html)

## Try it

Open [the offline preview](미리보기.html) locally after downloading the repository. Select **쟁점과 관점 보기**, expand **자료 정리 보기** and save the article. Saved articles stay in the browser. [Animated walkthrough](docs/gray-demo.gif)

Alternatively run `python server.py` with Python 3 and open [the review page](http://127.0.0.1:8765/?review=mbn). The fixed example needs no keys.

For live analysis, copy [.env.example](.env.example) to `.env`, set `EXAONE_API_KEY` and `TAVILY_API_KEY`, then restart the server. Shell variables take precedence. External providers receive the input and may charge for requests. Keep the server local.

The UI submits a URL or text to `POST /api/jobs`. Follow progress in **내 기록**. The legacy fast endpoint is `POST /api/analyze`.

## Tests

```sh
python -m unittest test_server.py test_local_http.py test_job_store.py test_harness.py
```

[Provider settings](EXAONE.md) · [Local review](LOCAL_REVIEW.md) · [Product plan](프로젝트-기획.md)
