"""Create the games-v1 index and point the `games` alias at it.

Same as running `PUT /games-v1` with the mapping below in Kibana Dev Tools.
"""
import os
import sys

from dotenv import load_dotenv
from elasticsearch import BadRequestError, Elasticsearch

INDEX = "games-v1"
ALIAS = "games"  # all reads and writes go through the alias, so a rebuilt index can be swapped in later
EMBEDDING_MODEL = ".jina-embeddings-v5-text-small"  # pinned so results don't change if Elastic's default does

MAPPINGS = {
    "properties": {
        "steam_appid": {"type": "keyword"},
        "name": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        "description": {"type": "text", "analyzer": "english", "copy_to": "description_semantic"},
        "description_semantic": {"type": "semantic_text", "inference_id": EMBEDDING_MODEL},
        "genres": {"type": "keyword"},
        "year": {"type": "integer"},
        "metacritic_score": {"type": "integer"},
    }
}


def main():
    load_dotenv()
    # Self-managed cluster: same call, with your own URL, e.g. https://localhost:9200
    es = Elasticsearch(os.environ["ES_URL"], api_key=os.environ["ES_API_KEY"])
    try:
        es.indices.create(index=INDEX, mappings=MAPPINGS, aliases={ALIAS: {}})
    except BadRequestError as e:
        if e.error == "resource_already_exists_exception":
            sys.exit(f"{INDEX} already exists, nothing to do.")
        raise
    print(f"Created {INDEX} with alias {ALIAS}.")


if __name__ == "__main__":
    main()
