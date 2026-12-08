"""Load data/steam_games_metacritic.csv into the `games` alias with the Bulk API.

Each game's Steam ID is its document ID, so running this again updates games instead of
duplicating them. Elastic creates the semantic embeddings for each description while indexing
(the mapping copies `description` into `description_semantic`), so no vectors are sent from here.
"""
import csv
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from elasticsearch import Elasticsearch, helpers

ALIAS = "games"
CSV_PATH = Path(__file__).parent / "data" / "steam_games_metacritic.csv"


def actions():
    with open(CSV_PATH, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            yield {
                "_index": ALIAS,
                "_id": row["steam_appid"],
                "_source": {
                    "steam_appid": row["steam_appid"],
                    "name": row["name"],
                    "year": int(row["year"]),
                    "genres": [g.strip() for g in row["genres"].split(",") if g.strip()],
                    "metacritic_score": int(row["metacritic_score"]),
                    "description": row["description"],
                },
            }


def main():
    load_dotenv()
    es = Elasticsearch(os.environ["ES_URL"], api_key=os.environ["ES_API_KEY"])
    # Small batches and a long timeout: each batch waits for Elastic to embed its descriptions.
    # max_retries re-sends documents rejected with 429 (busy) after a backoff.
    ok, errors = helpers.bulk(
        es.options(request_timeout=120), actions(), chunk_size=100, max_retries=3, raise_on_error=False
    )
    print(f"Indexed {ok} games, {len(errors)} failed.")
    for err in errors[:5]:
        print(err)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
