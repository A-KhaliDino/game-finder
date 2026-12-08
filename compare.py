"""Run one search three ways (keyword, semantic, hybrid) and print the results side by side.

Examples:
  python compare.py "relaxing game about farming with friends"
  python compare.py "scary game in space" --genre Indie --min-year 2015 --min-score 80
"""
import argparse
import os

from dotenv import load_dotenv
from elasticsearch import Elasticsearch

ALIAS = "games"
COL = 40  # characters per result column


def keyword_query(q):
    # Name matches count 3x, but only when most of the words match ("2<75%": searches of 1-2 words
    # need all of them, longer ones need 75%), so a title containing "about" or "with" isn't boosted
    # by filler words. Typo tolerance only on names, where people misspell titles.
    return {"bool": {"should": [
        {"match": {"name": {"query": q, "fuzziness": "AUTO", "minimum_should_match": "2<75%", "boost": 3}}},
        {"match": {"description": {"query": q}}},
    ]}}


def semantic_query(q):
    return {"semantic": {"field": "description_semantic", "query": q}}


def build_filters(genres, min_year=None, max_year=None, min_score=None):
    filters = [{"term": {"genres": g}} for g in genres]  # one term per genre, so all of them are required
    years = {op: v for op, v in (("gte", min_year), ("lte", max_year)) if v is not None}
    if years:
        filters.append({"range": {"year": years}})
    if min_score is not None:
        filters.append({"range": {"metacritic_score": {"gte": min_score}}})
    return filters


def retrievers(q, filters):
    keyword = {"standard": {"query": keyword_query(q), "filter": filters}}
    semantic = {"standard": {"query": semantic_query(q), "filter": filters}}
    # Reciprocal Rank Fusion merges the two lists by rank position, so their different score scales don't matter.
    hybrid = {"rrf": {"retrievers": [keyword, semantic], "rank_window_size": 50}}
    return {"Keyword": keyword, "Semantic": semantic, "Hybrid (RRF)": hybrid}


def cell(hit):
    s = hit["_source"]
    suffix = f" ({s['year']}, {s['metacritic_score']})"
    width = COL - 2 - len(suffix)
    name = s["name"] if len(s["name"]) <= width else s["name"][: width - 1] + "…"
    return name + suffix


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("query")
    p.add_argument("--genre", action="append", default=[], help="repeat to require several, e.g. --genre Indie --genre RPG")
    p.add_argument("--min-year", type=int)
    p.add_argument("--max-year", type=int)
    p.add_argument("--min-score", type=int, help="minimum Metacritic score")
    p.add_argument("--size", type=int, default=5, help="results per column (default 5)")
    args = p.parse_args()

    load_dotenv()
    es = Elasticsearch(os.environ["ES_URL"], api_key=os.environ["ES_API_KEY"])
    filters = build_filters(args.genre, args.min_year, args.max_year, args.min_score)

    columns = {}
    for label, retriever in retrievers(args.query, filters).items():
        hits = es.search(index=ALIAS, retriever=retriever, size=args.size, source=["name", "year", "metacritic_score"])
        columns[label] = [cell(h) for h in hits["hits"]["hits"]]

    print(f'Search: "{args.query}"' + (f"  filters: {filters}" if filters else ""))
    print("   " + "".join(label.ljust(COL) for label in columns))
    for i in range(max(map(len, columns.values()))):
        print(f"{i + 1:>2} " + "".join((c[i] if i < len(c) else "").ljust(COL) for c in columns.values()))
    if not any(columns.values()):
        print("   (no results)")


if __name__ == "__main__":
    main()
