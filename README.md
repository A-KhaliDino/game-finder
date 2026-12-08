# Game Finder

Search 4,187 Steam games by meaning, not just keywords, using Elasticsearch on Elastic Cloud and Python.
The goal is to compare three kinds of search on the same question, side by side:

- **Keyword search**: matches the words you type (with typo tolerance and English word roots)
- **Semantic search**: matches meaning, so *"relaxing game about farming with friends"* finds cozy co-op life sims
- **Hybrid search**: combines both rankings with Reciprocal Rank Fusion (RRF)

## Status

- [x] Create the index (`create_index.py`)
- [x] Load the games (`load_games.py`, Bulk API, about 30 seconds for 4,187 games)
- [x] Keyword vs semantic vs hybrid comparison, with genre, year and score filters (`compare.py`)
- [x] Ask questions from Claude Code through Elastic's MCP server (see below)

## Example

```
> python compare.py "relaxing game about farming with friends"
   Keyword                          Semantic                         Hybrid (RRF)
 1 Ooblets (2023, 62)               Fae Farm (2023, 75)              Ooblets (2023, 62)
 2 Pure Farming 2018 (2018, 69)     Ooblets (2023, 62)               Gleaner Heights (2018, 65)
 3 Gleaner Heights (2018, 65)       Pixel Galaxy (2015, 68)          Pure Farming 2018 (2018, 69)
 4 Wingspan (2020, 84)              Gleaner Heights (2018, 65)       Fae Farm (2023, 75)
 5 Farming Simulator 15 (2014, 64)  Forager (2019, 78)               It Takes Two Friend's Pass (2021, 89)
```

Filters apply to all three methods:

```
python compare.py "scary game in space" --genre Indie --min-year 2015 --min-score 80
```

`--genre` can be repeated (all listed genres are required); `--max-year` and `--size` are also available.

The keyword query weights name matches 3x, but only when most of the search's words match the name (`minimum_should_match: "2<75%"`). Without that rule, filler words in titles caused noise: *A Story About My Uncle* ranked for "about", *Alone With You* for "with". Typo tolerance applies to names only, so "stardew valey" still finds Stardew Valley.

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
5. Search:
   ```
   python compare.py "relaxing game about farming with friends"
   ```
   `python test_compare.py` runs an offline check of the filter builder.

## Use it from Claude Code (MCP)

Elastic's Agent Builder runs an MCP server in Kibana, so Claude Code can search the games index by itself and answer questions in plain English.

1. **Create a read-only API key.** In Kibana Dev Tools, run:
   ```
   POST /_security/api_key
   {
     "name": "game-finder-mcp",
     "expiration": "30d",
     "role_descriptors": {
       "game-finder-mcp": {
         "cluster": ["monitor_inference"],
         "indices": [
           { "names": ["games", "games-v1"], "privileges": ["read", "view_index_metadata"] }
         ],
         "applications": [
           {
             "application": "kibana-.kibana",
             "privileges": ["feature_agentBuilder.read", "feature_actions.read"],
             "resources": ["space:default"]
           }
         ]
       }
     }
   }
   ```
   The key can only read the games data. `monitor_inference` lets semantic searches use the Jina model. Copy the `encoded` value from the response.
2. **Copy the MCP server URL** in Kibana: Agent Builder → Tools → Manage MCP → Copy MCP Server URL. It ends in `/api/agent_builder/mcp`.
3. **Add the server to Claude Code** from this folder:
   ```
   claude mcp add --transport http elastic-games <MCP_SERVER_URL> --header "Authorization: ApiKey <ENCODED_KEY>"
   ```
   This uses Claude Code's default local scope: the connection is private to you and is stored in your Claude Code settings, not in this repo. **Don't add `--scope project`**: that writes the key into a `.mcp.json` file in the repo. If Claude Code says the server already exists, run `claude mcp remove elastic-games -s local` first.
4. **Start a new Claude Code session** in this folder, run `/mcp` to check that `elastic-games` is connected, and ask, for example:
   > Using elastic-games, find co-op farming games with a Metacritic score above 75 released after 2020.

   Claude Code shows each tool call and the query it sends. In testing it found Core Keeper (2024, 85) as the one clear match and said the index has no co-op field, so co-op can only be judged from the descriptions.

**403 Forbidden?** The key is missing `feature_agentBuilder.read`, or its `space:default` does not match the Kibana space in the MCP URL.

## Data

`data/steam_games_metacritic.csv` is adapted from the [Steam Games Dataset by Fronkon Games](https://huggingface.co/datasets/FronkonGames/steam-games-dataset), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The adapted CSV is shared under the same license.

Changes made to the original:

- Kept only games with a Metacritic score (4,257 of 124,146).
- Removed 7 games with no genre, description or usable release date, then removed duplicates, leaving 4,187 games.
- Kept 6 columns: `steam_appid`, `name`, `year`, `genres` (comma-separated), `metacritic_score`, `description`.
- Used Steam's short store description as `description`, and converted leftover HTML entities such as `&amp;` back to normal characters.
- Sorted by Metacritic score, highest first.
