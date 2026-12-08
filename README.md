# Game Finder

Search 4,187 Steam games by meaning, not just keywords, using Elasticsearch on Elastic Cloud and Python.
The goal is to compare three kinds of search on the same question, side by side:

- **Keyword search**: matches the words you type (with typo tolerance and English word roots)
- **Semantic search**: matches meaning, so *"relaxing game about farming with friends"* finds cozy co-op life sims
- **Hybrid search**: combines both rankings with Reciprocal Rank Fusion (RRF)

## Status

- [x] Create the index (`create_index.py`)
- [x] Load the games (`load_games.py`, Bulk API, about 30 seconds for 4,187 games)
- [ ] Keyword vs semantic vs hybrid comparison, with genre, year and score filters

## How it works

- Elasticsearch 9.6 on Elastic Cloud Hosted.
- One index, `games-v1`, behind the alias `games`. Code always uses the alias, so the index can be rebuilt and swapped in without code changes.
- Each game's Steam ID is its document ID, so reloading the data updates games instead of duplicating them.
- `description` is indexed twice: as English text for keyword search, and as a `semantic_text` field that Elastic turns into embeddings with **Jina embeddings v5** on the Elastic Inference Service. The script never handles vectors itself.

| Field | Type | Used for |
|---|---|---|
| `steam_appid` | keyword | Document ID |
| `name` | text + keyword | Keyword search (boosted), exact sorting |
| `description` | text (English analyzer) | Keyword search |
| `description_semantic` | semantic_text | Semantic search |
| `genres` | keyword (list) | Genre filters and counts |
| `year` | integer | Year-range filters |
| `metacritic_score` | integer | Minimum-score filters, sorting |

## Setup

1. Python 3.10 or later, and an Elasticsearch 9.x deployment ([Elastic Cloud has a free trial](https://www.elastic.co/cloud/trial)).
2. Install the dependencies:
   ```
   python -m venv .venv
   .venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in your Elasticsearch URL and API key. `.env` is git-ignored; never commit it.
4. Create the index, then load the games:
   ```
   python create_index.py
   python load_games.py
   ```

## Data

`data/steam_games_metacritic.csv` is adapted from the [Steam Games Dataset by Fronkon Games](https://huggingface.co/datasets/FronkonGames/steam-games-dataset), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The adapted CSV is shared under the same license.

Changes made to the original:

- Kept only games with a Metacritic score (4,257 of 124,146).
- Removed 7 games with no genre, description or usable release date, then removed duplicates, leaving 4,187 games.
- Kept 6 columns: `steam_appid`, `name`, `year`, `genres` (comma-separated), `metacritic_score`, `description`.
- Used Steam's short store description as `description`, and converted leftover HTML entities such as `&amp;` back to normal characters.
- Sorted by Metacritic score, highest first.
