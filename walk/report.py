from __future__ import annotations

import csv
import io
import json

from rich.console import Console
from rich.table import Table

from walk.scoring import WalkabilityResult


def format_table(result: WalkabilityResult) -> str:
    console = Console(width=120, force_terminal=False)
    output = io.StringIO()
    console.file = output

    console.print(f"[bold]Address:[/] {result.address}")
    console.print(f"[bold]Coordinates:[/] {result.lat:.4f}, {result.lon:.4f}")
    console.print(f"[bold]Score:[/] {result.score}/{result.max_score}")
    console.print()

    if result.errors:
        console.print("[yellow]Errors:[/]")
        for e in result.errors:
            console.print(f"  {e}")
        console.print()

    table = Table(title="Nearby POIs")
    table.add_column("Category", style="cyan")
    table.add_column("Name")
    table.add_column("Line Dist (mi)", justify="right")
    table.add_column("Walk Dist (mi)", justify="right")
    table.add_column("Walk Time (min)", justify="right")

    for d in result.details:
        line = f"{d.line_dist_mi:.2f}" if d.line_dist_mi != float("inf") else "—"
        walk = f"{d.walk_dist_mi:.2f}" if d.walk_dist_mi is not None else "—"
        time_ = f"{d.walk_time_min:.1f}" if d.walk_time_min is not None else "—"
        table.add_row(d.category, d.name, line, walk, time_)

    console.print(table)
    return output.getvalue()


def format_json(results: list[WalkabilityResult]) -> str:
    data = []
    for r in results:
        data.append(
            {
                "address": r.address,
                "lat": r.lat,
                "lon": r.lon,
                "score": r.score,
                "max_score": r.max_score,
                "details": [
                    {
                        "category": d.category,
                        "name": d.name,
                        "line_dist_mi": d.line_dist_mi,
                        "walk_dist_mi": d.walk_dist_mi,
                        "walk_time_min": d.walk_time_min,
                    }
                    for d in r.details
                ],
                "errors": r.errors,
            }
        )
    return json.dumps(data, indent=2)


def format_csv(results: list[WalkabilityResult]) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Address",
            "Lat",
            "Lon",
            "Score",
            "Category",
            "POI Name",
            "Line Dist (mi)",
            "Walk Dist (mi)",
            "Walk Time (min)",
        ]
    )
    for r in results:
        if r.details:
            for d in r.details:
                line = f"{d.line_dist_mi:.2f}" if d.line_dist_mi != float("inf") else ""
                walk = f"{d.walk_dist_mi:.2f}" if d.walk_dist_mi is not None else ""
                time_ = f"{d.walk_time_min:.1f}" if d.walk_time_min is not None else ""
                writer.writerow(
                    [r.address, r.lat, r.lon, r.score, d.category, d.name, line, walk, time_]
                )
        else:
            writer.writerow([r.address, r.lat, r.lon, r.score, "", "", "", "", ""])
    return output.getvalue()
