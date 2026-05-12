# walk

Score an address's walkability using OpenStreetMap data.

Evaluates how many essential amenities are within walking distance using real street network routing (not straight-line distance).

## How it works

1. **Geocode** the address via Nominatim
2. **Query** Overpass API for nearby POIs in 6 categories:
   - Grocery, Coffee, Restaurant, Bar, Post Office, Library
3. **Download** the walking street network via OSMnx
4. **Route** to each POI using NetworkX shortest-path on the walk network
5. **Score** 0–6 based on how many POI categories are within the radius (default 2 mi)

## Install

```bash
pip install -e .
```

Requires Python 3.10+.

## Usage

### Score a single address

```bash
walk score "123 Main St, Portland, OR"
```

Output (table):

```
Address: 123 Main St, Portland, OR
Score: 5/6

┌──────────────┬──────────────────────────┬────────────────┬───────────────┬─────────────────┐
│ Category     │ Name                     │ Line Dist (mi) │ Walk Dist (mi)│ Walk Time (min) │
├──────────────┼──────────────────────────┼────────────────┼───────────────┼─────────────────┤
│ Coffee       │ Some Cafe                │ 0.12           │ 0.18          │ 3.6             │
│ Restaurant   │ Some Restaurant          │ 0.08           │ 0.15          │ 3.0             │
│ Bar          │ Some Bar                 │ 0.22           │ 0.28          │ 5.6             │
│ Grocery      │ Some Market              │ 0.40           │ 0.52          │ 10.4            │
│ Post Office  │ Some Post Office         │ 0.63           │ 0.78          │ 15.6            │
│ Library      │ —                        │ —              │ —             │ —               │
└──────────────┴──────────────────────────┴────────────────┴───────────────┴─────────────────┘
```

### Score by coordinates

```bash
walk score "45.5152, -122.6784"
```

### Batch from file

```bash
walk batch addresses.txt
```

Accepts `.csv` (reads `address` column or first column) or plain text (one address per line).

### Options

| Flag | Default | Description |
|------|---------|-------------|
| `-o` / `--output` | `table` | Output format: `table`, `json`, `csv` |
| `--radius` | 2.0 | Search radius in miles |
| `--no-cache` | — | Skip disk caching for geocoding and network data |

### Output formats

```bash
walk score "123 Main St, Portland, OR" -o json
walk score "123 Main St, Portland, OR" -o csv
```

## Caching

- Geocode results cached in `cache/geocode.json`
- Street network cached in `cache/network.graphml`
- Overpass query results cached in `cache/*.json`

Use `--no-cache` to bypass.

## Project structure

```
walk/
├── cli.py       CLI entrypoint (click commands)
├── geocode.py   Address geocoding with disk cache + rate limiting
├── poi.py       Overpass API queries + POI categorization
├── route.py     OSMnx street network loading + walking distance routing
├── scoring.py   Walkability score calculation
└── report.py    Output formatting (table, JSON, CSV)
```

## Dependencies

- **geopy** — Nominatim geocoding
- **osmnx** — OpenStreetMap street network download
- **networkx** — Shortest-path routing on walk network
- **requests** — Overpass API queries
- **click** — CLI
- **rich** — Table output
