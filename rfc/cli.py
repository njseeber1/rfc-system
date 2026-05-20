"""
RFC CLI - Command-line interface for managing RFC documents.

Commands:
  rfc new      Create a new RFC from template
  rfc list     List all RFCs in a table
  rfc status   Update RFC status
  rfc index    Generate INDEX.md
  rfc show     Show RFC details in terminal
"""

import os
import re
import sys
from datetime import date
from pathlib import Path

import click
import yaml
from jinja2 import Environment, FileSystemLoader
from rich.console import Console
from rich.table import Table
from rich import box
from rich.panel import Panel
from rich.markdown import Markdown
from rich.text import Text

console = Console()

# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------

def _project_root() -> Path:
    """Return the root of the rfc-system project (where rfcs/ and metadata/ live)."""
    # Walk up from this file until we find a directory containing rfcs/
    candidate = Path(__file__).resolve().parent
    for _ in range(5):
        if (candidate / "rfcs").exists():
            return candidate
        candidate = candidate.parent
    # Fallback: current working directory
    return Path.cwd()


def _rfcs_dir() -> Path:
    return _project_root() / "rfcs"


def _metadata_dir() -> Path:
    return _project_root() / "metadata"


def _templates_dir() -> Path:
    return _project_root() / "templates"


# ---------------------------------------------------------------------------
# Status constants
# ---------------------------------------------------------------------------

VALID_STATUSES = ["draft", "review", "accepted", "rejected", "withdrawn"]

STATUS_COLORS = {
    "draft":     "yellow",
    "review":    "cyan",
    "accepted":  "green",
    "rejected":  "red",
    "withdrawn": "dim",
}

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _load_all_metadata() -> list[dict]:
    """Load and return all RFC metadata files, sorted by RFC number."""
    meta_dir = _metadata_dir()
    if not meta_dir.exists():
        return []

    records = []
    for path in sorted(meta_dir.glob("RFC-*.yaml")):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            data["_meta_path"] = str(path)
            records.append(data)

    records.sort(key=lambda r: r.get("number", 0))
    return records


def _load_metadata(rfc_number: int) -> dict | None:
    """Load metadata for a specific RFC number. Returns None if not found."""
    meta_dir = _metadata_dir()
    path = meta_dir / f"RFC-{rfc_number:04d}.yaml"
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
        data["_meta_path"] = str(path)
        return data


def _save_metadata(data: dict) -> None:
    """Save metadata dict back to its YAML file."""
    path = data.get("_meta_path")
    if not path:
        number = data.get("number", 0)
        path = str(_metadata_dir() / f"RFC-{number:04d}.yaml")

    # Remove internal key before writing
    clean = {k: v for k, v in data.items() if not k.startswith("_")}
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(clean, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


def _next_rfc_number() -> int:
    """Return the next available RFC number."""
    records = _load_all_metadata()
    if not records:
        return 1
    return max(r.get("number", 0) for r in records) + 1


def _slug(title: str) -> str:
    """Convert a title to a URL/filename-friendly slug."""
    slug = title.lower()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s]+", "-", slug.strip())
    slug = re.sub(r"-+", "-", slug)
    return slug[:60]


def _rfc_filename(number: int, title: str) -> str:
    return f"RFC-{number:04d}-{_slug(title)}.md"


def _status_badge(status: str) -> Text:
    color = STATUS_COLORS.get(status, "white")
    return Text(status.upper(), style=f"bold {color}")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

@click.group()
@click.version_option(version="1.0.0", prog_name="rfc")
def cli():
    """RFC - Manage Request for Comments documents for your engineering org.

    \b
    Typical workflow:
      rfc new --title "Adopt GraphQL" --author "Jane Smith"
      rfc list
      rfc status 3 --set review
      rfc index
    """
    pass


# ---------------------------------------------------------------------------
# rfc new
# ---------------------------------------------------------------------------

@cli.command("new")
@click.option("--title", required=True, help="Title of the RFC.")
@click.option("--author", required=True, help="Author name.")
@click.option("--summary", default="", help="One-line summary (optional).")
def new_rfc(title: str, author: str, summary: str):
    """Create a new RFC from the standard template."""
    rfcs_dir = _rfcs_dir()
    meta_dir = _metadata_dir()
    templates_dir = _templates_dir()

    rfcs_dir.mkdir(parents=True, exist_ok=True)
    meta_dir.mkdir(parents=True, exist_ok=True)

    number = _next_rfc_number()
    today = date.today().isoformat()
    filename = _rfc_filename(number, title)
    rfc_path = rfcs_dir / filename
    meta_path = meta_dir / f"RFC-{number:04d}.yaml"

    # Render template
    if not templates_dir.exists():
        console.print(f"[red]Error:[/red] templates directory not found at {templates_dir}")
        sys.exit(1)

    env = Environment(loader=FileSystemLoader(str(templates_dir)), keep_trailing_newline=True)
    template = env.get_template("rfc.md.j2")

    rendered = template.render(
        number=f"{number:04d}",
        title=title,
        author=author,
        date=today,
        status="draft",
        summary=summary or f"[One-sentence summary of the proposal]",
    )

    with open(rfc_path, "w", encoding="utf-8") as f:
        f.write(rendered)

    # Write metadata
    metadata = {
        "number": number,
        "title": title,
        "author": author,
        "status": "draft",
        "created": today,
        "updated": today,
        "filename": filename,
        "summary": summary or "",
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        yaml.dump(metadata, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

    console.print()
    console.print(Panel(
        f"[bold green]RFC-{number:04d}[/bold green] created successfully.\n\n"
        f"  [bold]Title:[/bold]  {title}\n"
        f"  [bold]Author:[/bold] {author}\n"
        f"  [bold]Status:[/bold] draft\n"
        f"  [bold]File:[/bold]   rfcs/{filename}",
        title="[bold]New RFC Created[/bold]",
        border_style="green",
    ))
    console.print()
    console.print(f"Edit your RFC: [cyan]rfcs/{filename}[/cyan]")
    console.print(f"Update status: [cyan]rfc status {number} --set review[/cyan]")
    console.print()


# ---------------------------------------------------------------------------
# rfc list
# ---------------------------------------------------------------------------

@cli.command("list")
@click.option("--status", default=None, help="Filter by status (draft/review/accepted/rejected/withdrawn).")
def list_rfcs(status: str | None):
    """List all RFCs in a formatted table."""
    records = _load_all_metadata()

    if status:
        status = status.lower()
        if status not in VALID_STATUSES:
            console.print(f"[red]Error:[/red] Invalid status '{status}'. Choose from: {', '.join(VALID_STATUSES)}")
            sys.exit(1)
        records = [r for r in records if r.get("status") == status]

    if not records:
        console.print("[dim]No RFCs found.[/dim]" if not status else f"[dim]No RFCs with status '{status}'.[/dim]")
        return

    table = Table(
        title="Request for Comments",
        box=box.ROUNDED,
        show_lines=False,
        header_style="bold magenta",
        title_style="bold",
    )

    table.add_column("Number", style="bold cyan", no_wrap=True, width=10)
    table.add_column("Title", min_width=30)
    table.add_column("Author", width=20)
    table.add_column("Status", width=12)
    table.add_column("Created", width=12)

    for r in records:
        number = r.get("number", 0)
        s = r.get("status", "draft")
        color = STATUS_COLORS.get(s, "white")
        table.add_row(
            f"RFC-{number:04d}",
            r.get("title", ""),
            r.get("author", ""),
            Text(s.upper(), style=f"bold {color}"),
            r.get("created", ""),
        )

    console.print()
    console.print(table)
    console.print(f"\n[dim]{len(records)} RFC(s) total[/dim]")
    console.print()


# ---------------------------------------------------------------------------
# rfc status
# ---------------------------------------------------------------------------

@cli.command("status")
@click.argument("rfc_number", type=int)
@click.option("--set", "new_status", required=True,
              type=click.Choice(VALID_STATUSES, case_sensitive=False),
              help="New status to set.")
def set_status(rfc_number: int, new_status: str):
    """Update the status of an RFC.

    RFC_NUMBER is the integer RFC number (e.g. 3 for RFC-0003).
    """
    data = _load_metadata(rfc_number)
    if data is None:
        console.print(f"[red]Error:[/red] RFC-{rfc_number:04d} not found.")
        sys.exit(1)

    old_status = data.get("status", "draft")
    new_status = new_status.lower()

    if old_status == new_status:
        console.print(f"[yellow]RFC-{rfc_number:04d}[/yellow] is already [bold]{new_status}[/bold]. No change made.")
        return

    data["status"] = new_status
    data["updated"] = date.today().isoformat()
    _save_metadata(data)

    # Update status line in the RFC markdown file
    rfcs_dir = _rfcs_dir()
    filename = data.get("filename", "")
    rfc_path = rfcs_dir / filename
    if rfc_path.exists():
        content = rfc_path.read_text(encoding="utf-8")
        content = re.sub(
            r"^(\*\*Status:\*\*\s*)(.+)$",
            f"**Status:** {new_status}",
            content,
            flags=re.MULTILINE,
        )
        rfc_path.write_text(content, encoding="utf-8")

    old_color = STATUS_COLORS.get(old_status, "white")
    new_color = STATUS_COLORS.get(new_status, "white")

    console.print()
    console.print(
        f"[bold]RFC-{rfc_number:04d}[/bold] status updated: "
        f"[{old_color}]{old_status.upper()}[/{old_color}] -> "
        f"[bold {new_color}]{new_status.upper()}[/bold {new_color}]"
    )
    console.print()


# ---------------------------------------------------------------------------
# rfc show
# ---------------------------------------------------------------------------

@cli.command("show")
@click.argument("rfc_number", type=int)
def show_rfc(rfc_number: int):
    """Show the full details of an RFC in the terminal.

    RFC_NUMBER is the integer RFC number (e.g. 3 for RFC-0003).
    """
    data = _load_metadata(rfc_number)
    if data is None:
        console.print(f"[red]Error:[/red] RFC-{rfc_number:04d} not found.")
        sys.exit(1)

    rfcs_dir = _rfcs_dir()
    filename = data.get("filename", "")
    rfc_path = rfcs_dir / filename

    s = data.get("status", "draft")
    color = STATUS_COLORS.get(s, "white")

    header = (
        f"[bold cyan]RFC-{rfc_number:04d}[/bold cyan]  "
        f"[bold]{data.get('title', '')}[/bold]\n\n"
        f"  Author:  {data.get('author', '')}\n"
        f"  Status:  [{color}]{s.upper()}[/{color}]\n"
        f"  Created: {data.get('created', '')}\n"
        f"  Updated: {data.get('updated', '')}"
    )

    console.print()
    console.print(Panel(header, border_style="cyan"))

    if rfc_path.exists():
        content = rfc_path.read_text(encoding="utf-8")
        # Strip the front matter header block (first 8 lines) to avoid duplication
        lines = content.split("\n")
        # Find the first section header after the meta block
        body_start = 0
        for i, line in enumerate(lines):
            if line.startswith("## ") and i > 3:
                body_start = i
                break
        body = "\n".join(lines[body_start:])
        console.print(Markdown(body))
    else:
        console.print(f"[yellow]Warning:[/yellow] RFC file not found at rfcs/{filename}")

    console.print()


# ---------------------------------------------------------------------------
# rfc index
# ---------------------------------------------------------------------------

@cli.command("index")
@click.option("--output", default="INDEX.md", help="Output filename (default: INDEX.md).")
def generate_index(output: str):
    """Generate an INDEX.md listing all RFCs organized by status."""
    records = _load_all_metadata()
    root = _project_root()

    today = date.today().isoformat()

    # Group by status in display order
    order = ["accepted", "review", "draft", "rejected", "withdrawn"]
    grouped: dict[str, list[dict]] = {s: [] for s in order}
    for r in records:
        s = r.get("status", "draft")
        if s in grouped:
            grouped[s].append(r)
        else:
            grouped.setdefault(s, []).append(r)

    status_labels = {
        "accepted":  "Accepted",
        "review":    "Under Review",
        "draft":     "Draft",
        "rejected":  "Rejected",
        "withdrawn": "Withdrawn",
    }

    lines = [
        "# RFC Index",
        "",
        f"*Generated on {today}. {len(records)} RFC(s) total.*",
        "",
        "---",
        "",
    ]

    # Table of contents
    lines.append("## Contents")
    lines.append("")
    for s in order:
        group = grouped.get(s, [])
        if group:
            lines.append(f"- [{status_labels[s]}](#{s}) ({len(group)})")
    lines.append("")
    lines.append("---")
    lines.append("")

    for s in order:
        group = grouped.get(s, [])
        if not group:
            continue

        label = status_labels[s]
        lines.append(f"## {label} {{#{s}}}")
        lines.append("")
        lines.append("| Number | Title | Author | Created |")
        lines.append("|--------|-------|--------|---------|")

        for r in group:
            number = r.get("number", 0)
            num_str = f"RFC-{number:04d}"
            title = r.get("title", "")
            author = r.get("author", "")
            created = r.get("created", "")
            filename = r.get("filename", "")
            link = f"[{num_str}](rfcs/{filename})"
            lines.append(f"| {link} | {title} | {author} | {created} |")

        lines.append("")

    output_path = root / output
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
        f.write("\n")

    console.print()
    console.print(f"[green]Index generated:[/green] {output} ({len(records)} RFCs)")
    console.print()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    cli()
