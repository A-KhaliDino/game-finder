"""Offline check of compare.py's filter builder (no cluster needed): python test_compare.py"""
from compare import build_filters

assert build_filters([]) == []
assert build_filters(["Indie", "RPG"], min_year=2015, min_score=80) == [
    {"term": {"genres": "Indie"}},
    {"term": {"genres": "RPG"}},
    {"range": {"year": {"gte": 2015}}},
    {"range": {"metacritic_score": {"gte": 80}}},
]
assert build_filters([], max_year=2010) == [{"range": {"year": {"lte": 2010}}}]
print("build_filters OK")
