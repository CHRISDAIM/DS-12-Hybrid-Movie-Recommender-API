# Hybrid Media Recommender API

Suggest movies after a viewer shares a few liked titles; fall back to popularity without explicit preferences.

**Status:** Reproducible portfolio demonstration with measured benchmark results; not a production system.

## What the evaluation showed

On **212** held-out users with observed relevant items, hybrid nDCG@10 was **0.275** vs **0.274** for collaborative-only and **0.267** for popularity; 136 had no positive ratings in training and used the same fallback. The hybrid gain is small and no uncertainty test here establishes superiority.


[Verified evaluation output](outputs/report.json) · [Interactive decision dashboard](site/index.html)

Use ranking quality to decide whether the extra complexity deserves an online test. The local API accepts movie IDs rather than logins and demonstrates cold-start behaviour. The serving demo refits on all benchmark ratings, unlike the evaluation.

## Reproduce

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python recommender.py
python -m pytest -q
python refresh_dashboard.py
python -m http.server 8000 --directory site
```

Open http://localhost:8000. The first pipeline run downloads original data to an ignored local cache. Set `PORTFOLIO_DATA_DIR` to reuse a local source cache. The output records the archive hash and ingestion URL; data files and customer identifiers are not published. To deploy the report container, run `docker build -t ds-12 .` and `docker run --rm -p 127.0.0.1:8000:8000 ds-12`.

The local inference API is separate from the benchmark dashboard. After training, run `python rec_api.py` and try `curl 'http://127.0.0.1:8001/recommend?liked=1,7&k=5'`. Look up IDs via `/search?q=toy`, check `/health`, or omit liked IDs to test the fallback. Bind to loopback only; add production controls before exposing it.

## Source and benchmark

- [Original data publisher and terms](https://grouplens.org/datasets/movielens/100k/). Data are independently governed by the publisher's terms; no raw source data are redistributed here.
- Blend positive-rating item cosine, genre cosine and a popularity prior. Tune the collaborative weight on a chronological validation slice and evaluate Recall and nDCG@10 on the later test slice with popularity, collaborative and genre baselines. Warm versus no-positive-history slices are reported. Exclude items with a recorded training-period rating for the evaluated user.

## Limits and monitoring

MovieLens is a historical explicit-rating benchmark. Unrated movies are unobserved, not dislikes. Legacy catalog and ratings are not evidence of modern streaming engagement; cold users should not be assumed demographically comparable.

- recommended coverage at K, popularity concentration and cold-start rate
- validate time-based ranking when new ratings mature
- measure exposure and actual usage only via randomized online test
