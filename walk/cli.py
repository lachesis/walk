from __future__ import annotations

import csv
import io
import re
import sys
from pathlib import Path

import click

from walk.geocode import geocode, geocode_batch
from walk.poi import CATEGORY_TAGS, find_pois_bbox
from walk.report import format_csv, format_json, format_table
from walk.route import get_network_cached
from walk.scoring import score_location


def _parse_coords(text: str) -> tuple[float, float] | None:
    m = re.match(r"^(-?\d+\.?\d*)\s*[,;]\s*(-?\d+\.?\d*)$", text.strip())
    if m:
        return (float(m.group(1)), float(m.group(2)))
    return None


def _read_addresses(path: str) -> list[str]:
    p = Path(path)
    if not p.exists():
        raise click.BadParameter(f"File not found: {path}")

    text = p.read_text(encoding="utf-8").strip()
    if not text:
        return []

    if p.suffix.lower() == ".csv":
        reader = csv.DictReader(io.StringIO(text))
        if "address" in (reader.fieldnames or []):
            return [row["address"] for row in reader if row.get("address")]
        first_col = next(iter(reader.fieldnames or []), None)
        if first_col:
            reader = csv.reader(io.StringIO(text))
            return [row[0] for row in reader if row]
        return []

    return [line.strip() for line in text.split("\n") if line.strip()]


def _build_bbox(
    coords: list[tuple[float, float]], radius_miles: float
) -> tuple[float, float, float, float]:
    lat_deg_per_mi = 1.0 / 69.0
    lon_deg_per_mi = 1.0 / (69.0 * abs(__import__("math").cos(__import__("math").radians(sum(c[0] for c in coords) / len(coords)))))
    if lon_deg_per_mi == 0:
        lon_deg_per_mi = 1.0 / 69.0

    lats = [c[0] for c in coords]
    lons = [c[1] for c in coords]
    return (
        min(lats) - radius_miles * lat_deg_per_mi,
        min(lons) - radius_miles * lon_deg_per_mi,
        max(lats) + radius_miles * lat_deg_per_mi,
        max(lons) + radius_miles * lon_deg_per_mi,
    )


@click.group()
def cli():
    pass


@cli.command()
@click.argument("location")
@click.option("-o", "--output", type=click.Choice(["table", "json", "csv"]), default="table")
@click.option("--no-cache", is_flag=True, help="Skip caching")
@click.option("--radius", type=float, default=2.0, help="Radius in miles")
def score(location: str, output: str, no_cache: bool, radius: float):
    """Score a single address or lat,lon coordinates."""
    coords = _parse_coords(location)
    if coords:
        lat, lon = coords
        address = f"{lat},{lon}"
    else:
        try:
            lat, lon = geocode(location, use_cache=not no_cache)
            address = location
        except ValueError as e:
            click.echo(f"Error: {e}", err=True)
            sys.exit(1)

    bbox = _build_bbox([(lat, lon)], radius)
    pois = find_pois_bbox(*bbox)
    G = get_network_cached(bbox, use_cache=not no_cache)
    result = score_location(address, lat, lon, pois, G, radius_miles=radius)

    if output == "json":
        click.echo(format_json([result]))
    elif output == "csv":
        click.echo(format_csv([result]))
    else:
        click.echo(format_table(result))


@cli.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("-o", "--output", type=click.Choice(["table", "json", "csv"]), default="table")
@click.option("--no-cache", is_flag=True)
@click.option("--radius", type=float, default=2.0)
def batch(file: str, output: str, no_cache: bool, radius: float):
    """Score multiple addresses from a file."""
    addresses = _read_addresses(file)
    if not addresses:
        click.echo("No addresses found in file.", err=True)
        sys.exit(1)

    geocoded = geocode_batch(addresses, use_cache=not no_cache)
    valid = [(addr, c) for addr, c in geocoded.items() if c is not None]
    if not valid:
        click.echo("Could not geocode any addresses.", err=True)
        sys.exit(1)

    coords = [c for _, c in valid]
    bbox = _build_bbox(coords, radius)
    click.echo(f"Fetching POIs in region...", err=True)
    pois = find_pois_bbox(*bbox)
    click.echo(f"Found {len(pois)} POIs. Loading street network...", err=True)
    G = get_network_cached(bbox, use_cache=not no_cache)

    results = []
    for addr, (lat, lon) in valid:
        result = score_location(addr, lat, lon, pois, G, radius_miles=radius)
        results.append(result)

    if output == "json":
        click.echo(format_json(results))
    elif output == "csv":
        click.echo(format_csv(results))
    else:
        for r in results:
            click.echo(format_table(r))
