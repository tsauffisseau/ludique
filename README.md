# ludique

[![CI](https://github.com/tsauffisseau/ludique/actions/workflows/ci.yml/badge.svg)](https://github.com/tsauffisseau/ludique/actions/workflows/ci.yml)

Where are the gaps in the board game market? Which kinds of games do players rate highly,
but publishers rarely make?

This is the second version of [boardgame_analysis](https://github.com/tsauffisseau/boardgame_analysis).
The first one was a set of notebooks on a static Kaggle export. This time I wanted to build
the whole chain properly:

- pull the data from the BoardGameGeek API myself;
- keep the raw responses and clean them in a separate step;
- model everything in PostgreSQL as a star schema;
- take a new snapshot every week to follow the ranking over time;
- answer the questions with SQL, a bit of clustering and a small Streamlit dashboard.

Stack: Python, PostgreSQL, SQL, pandas, scikit-learn, Streamlit, Docker, GitHub Actions.

## What I found

The numbers come from 4,364 games drawn at random from BoardGameGeek, in two snapshots
taken in November 2026. 1,024 of these games have at least 30 ratings; BGG uses the same
threshold for its own ranking, so I only compute average ratings on those.

**1. The gap is in story-driven games you can play solo.** Campaign games with an
exploration theme average 8.1/10, and there are only 10 of them in my sample. The next
best niches are close relatives: solo exploration games, solo civilization games and
campaign adventure games.

**2. Solo play is where the market is going.** Solo games went from 1.3% of the games
released between 2000 and 2014 to 9.5% of those released since 2015. Players also rate
them 0.65 points above average. Roll-and-move games (Monopoly-style dice-and-track games)
go the other way: their share of releases has dropped by three quarters, and they are
the worst-rated mechanic.

![Momentum vs rating lift by mechanic](docs/img/mechanics_momentum.png)

*Each dot is a mechanic. To the right means it is used in a growing share of new games;
higher means its games are rated above average.*

**3. One type of game owns the market.** I grouped games by duration, complexity and
popularity with K-means, using the games with at least 30 ratings. Three groups came out.
Mid-length strategy games that are already popular make up 21% of these games but 83% of
the copies people own. Quick family games are half of them, but only 9% of owned copies.

![Games by segment](docs/img/segments.png)

A side result: heavier games get better ratings (correlation 0.52), but they are barely
more owned (0.23).

The full dashboard is in [docs/img/dashboard.png](docs/img/dashboard.png).

## How it works

```mermaid
flowchart LR
    API[BGG XML API] --> B[Bronze<br/>raw XML in Parquet]
    B --> S[Silver<br/>clean, validated tables]
    S --> G[PostgreSQL<br/>star schema + history]
    G --> M[SQL marts<br/>+ K-means]
    M --> D[Streamlit dashboard]
```

1. **Extract.** `extract.py` asks the API for games in batches of 20 (the API maximum).
   It waits between calls and retries when BGG says it's busy. Every response is saved
   as-is, with the time and the URL.
2. **Clean.** `transform.py` parses the XML, fixes the types, and keeps one snapshot per
   game per day. Each record is checked against a Pydantic model, and anything invalid
   goes to a separate quarantine table instead of disappearing.
3. **Load.** `load.py` copies the clean tables into PostgreSQL, then runs the SQL files in
   `sql/` in dependency order, in a single transaction. If one model fails, nothing changes.
4. **Analyse.** The `marts` views answer one question each. `clustering.py` runs the K-means.
   `sql/analysis/` has six commented queries: window functions, CTEs, ranking per group.
5. **Check.** Fifteen SQL tests (unique keys, foreign keys, value ranges, non-empty
   tables) run at the end. If one fails, the pipeline stops.

## Data model

```mermaid
erDiagram
    dim_game ||--o{ fact_game_snapshot : ""
    dim_date ||--o{ fact_game_snapshot : ""
    dim_year ||--o{ fact_game_snapshot : ""
    dim_game ||--o{ bridge_game_mechanic : ""
    dim_mechanic ||--o{ bridge_game_mechanic : ""

    fact_game_snapshot {
        int game_id
        int snapshot_date_key
        int year_published
        float average_rating
        int users_rated
        int bgg_rank
        float weight_complexity
        int owned
        int wishing
    }
    dim_game {
        int game_id
        string game_name
        int playing_time
        int min_players
        int max_players
    }
    bridge_game_mechanic {
        int game_id
        int mechanic_id
        float allocation_weight
    }
```

The fact table has one row per game per snapshot. Categories, designers and publishers
work exactly like mechanics: one dimension plus one bridge table each. The bridge tables
exist because a game has several mechanics. The `allocation_weight` column splits a
game's numbers between its mechanics, so that totals by mechanic don't count the same
game several times.

New snapshots are added without reloading the history. Only dates after the last loaded
one are processed. All the columns are described in [docs/data_dictionary.md](docs/data_dictionary.md).

## Running it

```bash
docker compose up --build
```

This starts PostgreSQL, runs the pipeline and opens the dashboard on http://localhost:8501.

The repository ships **synthetic data**, not real BGG data: the API licence doesn't allow
redistributing it. `scripts/generate_synthetic_sample.py` generates invented games in the
exact XML format of the API, so the whole pipeline runs without a token. The results above
come from real data that I keep locally.

To run it on real data, register an app on BoardGameGeek, put the token in `.env` (see
`.env.example`), then:

```bash
python -m bgg_pipeline run --source api --random 15000   # about 40 minutes
python -m bgg_pipeline refresh                           # once a week afterwards
```

Other useful commands: `make test` (29 tests, needs `make db` first), `make analysis` (the
SQL queries), `make export` (Parquet export). There is also an optional upload to S3, with
Athena table definitions in `sql/athena/`.

## Things I ran into

- **BGG writes 0 when it doesn't know.** A complexity of 0, a publication year of 0, an
  average of 0. If you keep these zeros, every average goes down. They are turned into
  NULL during cleaning.
- **One game broke my niche score.** A Kickstarter game planned for 2027 had 763 people
  wishing for it and 5 owning it, and it ended up first on its own. Games that are not
  out yet are now excluded, and the score is less sensitive to extreme values.
- **The API pushes back.** During the first big download (750 calls), BGG answered "too
  many requests" 96 times. Since the client waits and retries, no data was lost.
- **I couldn't publish the data.** I only realised it when reading the API terms. That's
  why I wrote the synthetic data generator, and the real data stays out of the repo.
- **Re-running the weekly load rewrote unchanged rows.** A test caught it: the
  `loaded_at` dates were changing for no reason. The update now only applies when a value
  actually changed.

## Limits and next steps

- Only two snapshots for now, two days apart. The ranking trends will mean more after a
  few months of weekly refreshes.
- BGG has no sales data. I use "owned" and "wishlisted" counts instead, and BGG users are
  enthusiasts, not the general public.
- 1,024 well-rated games is enough for mechanics and themes, but some niches only have
  5–10 games behind them.
- The dashboard only runs locally. Next step: deploy it with the synthetic data.

## Repository layout

```
src/bgg_pipeline/   Python pipeline (extract, transform, load, clustering, quality checks)
sql/                staging, intermediate, star schema, marts, analysis queries, tests
dashboard/          Streamlit app
tests/              pytest (needs PostgreSQL)
sample_data/        synthetic sample
scripts/            sample generators
docs/               data dictionary, screenshots, data quality report on real data
```

---

Data from [BoardGameGeek](https://boardgamegeek.com), used under the
[XML API terms](https://boardgamegeek.com/xmlapi/termsofuse) for a non-commercial project.
Powered by BGG. This project is not affiliated with BoardGameGeek.
