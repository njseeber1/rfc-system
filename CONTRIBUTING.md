# Contributing to rfc-system

Thank you for your interest in contributing. This document covers how to set up a development
environment, run the tool locally, and submit changes.

---

## Development Setup

**Prerequisites:** Python 3.10 or later, `git`.

```bash
git clone https://github.com/njseeber1/rfc-system.git
cd rfc-system

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate     # macOS / Linux
.venv\Scripts\activate        # Windows

# Install in editable mode with all dependencies
pip install -e .
```

Verify the install:

```bash
rfc --version
rfc --help
```

---

## Project Layout

```
rfc/cli.py          The entire CLI - all commands live here.
templates/          Jinja2 templates. rfc.md.j2 is the RFC document template.
rfcs/               Sample RFC documents (Markdown).
metadata/           Machine-readable metadata for each RFC (YAML).
```

The CLI is intentionally kept in a single file (`cli.py`). For a tool of this scope, a single
well-organized file is easier to navigate than a scattered module hierarchy.

---

## Making Changes

### Adding a CLI command

Commands are Click-decorated functions in `rfc/cli.py`, registered with the `@cli.command()`
decorator. Follow the pattern of existing commands. Use `rich` for all terminal output - raw
`print()` calls are not acceptable.

### Modifying the RFC template

The template lives at `templates/rfc.md.j2`. It uses Jinja2 syntax. The template is rendered
when `rfc new` is called. Variables available in the template:

| Variable  | Description                              |
|-----------|------------------------------------------|
| `number`  | Zero-padded RFC number string (e.g. `0005`) |
| `title`   | RFC title                                |
| `author`  | Author name                              |
| `date`    | ISO date string (YYYY-MM-DD)             |
| `status`  | Initial status (`draft`)                 |
| `summary` | Optional one-line summary                |

### Modifying metadata structure

The YAML metadata schema is defined implicitly by the `new_rfc` command and consumed by
`_load_all_metadata()`. If you add a field, update both the writer and all readers, and
document the new field in this file.

---

## Code Style

- Follow PEP 8.
- Use type annotations for all function signatures.
- Keep functions short and single-purpose.
- Use `rich` for all terminal output.
- No print statements in production code paths.

---

## Submitting a Pull Request

1. Fork the repository and create a branch from `main`.
2. Make your changes.
3. Test manually: run each affected command against the sample RFCs.
4. Open a pull request with a clear description of what changed and why.

There are no automated tests in the current version of this project (see the open issue for
test coverage). Manual verification against the sample RFC dataset is the current standard.

---

## Reporting Issues

Open an issue on GitHub with:
- What you expected to happen
- What actually happened
- The command you ran and any error output
- Your Python version (`python --version`)

---

## Questions

Open an issue or reach out via GitHub Discussions.
