# rfc-system

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A command-line tool for managing Request for Comments (RFC) documents in engineering
organizations. Create RFCs from a standard template, track their status through a defined
lifecycle, list them in a formatted table, and generate a navigable index - all from the
terminal.

```
$ rfc list

  Request for Comments
 +-----------+------------------------------------------+-------------+----------+--------------+
 | Number    | Title                                    | Author      | Status   | Created      |
 +-----------+------------------------------------------+-------------+----------+--------------+
 | RFC-0001  | Adopt TypeScript for all new frontend... | Nick Seeber | ACCEPTED | 2024-01-15   |
 | RFC-0002  | Migrate from Jenkins to GitHub Actions   | Nick Seeber | ACCEPTED | 2024-02-12   |
 | RFC-0003  | Implement feature flags using LaunchDa.. | Sarah Chen  | REVIEW   | 2024-03-18   |
 | RFC-0004  | Adopt trunk-based development            | Marcus Webb | DRAFT    | 2024-04-10   |
 +-----------+------------------------------------------+-------------+----------+--------------+
```

---

## Why RFCs?

Engineering teams make dozens of consequential decisions every year. How they make those decisions
- and whether anyone can understand why those decisions were made twelve months later - has an
outsized effect on team velocity, alignment, and trust.

**RFCs give decisions a home.** A decision made in a Slack thread or a meeting is a decision that
exists only in the memories of the people who were there. An RFC is a persistent artifact that
new engineers can read, that can be linked in code comments, and that documents not just what
was decided but why.

**RFCs create alignment before work begins.** A proposal written down is a proposal that can be
disagreed with on its merits. It forces the author to think through tradeoffs, alternatives, and
unresolved questions before anyone writes code. This surfaces disagreements early, when changing
course is cheap.

**RFCs are not bureaucracy.** A well-run RFC process does not slow teams down - it prevents the
slower and more painful rework that comes from shipping something the team would have disagreed
with if they had been consulted. The RFC is a time investment that pays back at code review,
at planning, and at incident post-mortems.

**RFCs build institutional memory.** The question "why do we do it this way?" is one of the most
common questions on any engineering team. RFCs are the answer. They are a historical record of
the team's thinking, not just its output.

---

## RFC Lifecycle

```
                  +---------+
                  |  DRAFT  |  <-- Author writes and refines
                  +---------+
                       |
                       | Author shares for comment
                       v
                  +---------+
                  | REVIEW  |  <-- Team reads, comments, debates
                  +---------+
                      / \
                     /   \
                    v     v
              +----------+  +-----------+
              | ACCEPTED |  | REJECTED  |
              +----------+  +-----------+
                    |
                    | (If circumstances change)
                    v
              +-----------+
              | WITHDRAWN |
              +-----------+
```

| Status      | Meaning                                                              |
|-------------|----------------------------------------------------------------------|
| `draft`     | Work in progress. Author is still refining the proposal.            |
| `review`    | Ready for team feedback. Comment period is open.                    |
| `accepted`  | Decision made. The proposal will be implemented.                    |
| `rejected`  | Decision made. The proposal will not be implemented (with reasons). |
| `withdrawn` | Author has withdrawn the proposal before a decision was reached.    |

---

## Installation

**From source (recommended for development):**

```bash
git clone https://github.com/njseeber1/rfc-system.git
cd rfc-system
pip install -e .
```

**From PyPI (once published):**

```bash
pip install rfc-system
```

**Requirements:** Python 3.10 or later.

---

## Usage

### Create a new RFC

```bash
rfc new --title "Adopt GraphQL for our public API" --author "Jane Smith"
```

This creates:
- `rfcs/RFC-0005-adopt-graphql-for-our-public-api.md` - pre-filled template, ready to edit
- `metadata/RFC-0005.yaml` - machine-readable metadata

The RFC number is automatically incremented based on existing RFCs.

### List all RFCs

```bash
rfc list
```

Filter by status:

```bash
rfc list --status review
rfc list --status accepted
```

### Update RFC status

```bash
# Move to review when ready for team feedback
rfc status 5 --set review

# Accept or reject after discussion
rfc status 5 --set accepted
rfc status 5 --set rejected

# Withdraw if no longer relevant
rfc status 5 --set withdrawn
```

### View an RFC in the terminal

```bash
rfc show 3
```

### Generate the index

```bash
rfc index
```

Writes `INDEX.md` to the project root - a Markdown table of all RFCs organized by status,
ready to use as a repository landing page.

---

## Project Structure

```
rfc-system/
- rfc/
  - __init__.py
  - cli.py              # All CLI commands
- templates/
  - rfc.md.j2           # Jinja2 RFC template
- rfcs/                 # RFC documents (Markdown)
  - RFC-0001-*.md
  - RFC-0002-*.md
- metadata/             # Machine-readable RFC metadata (YAML)
  - RFC-0001.yaml
  - RFC-0002.yaml
- INDEX.md              # Generated index (run: rfc index)
- pyproject.toml
- requirements.txt
```

---

## Running the Sample RFCs

The repository ships with four sample RFCs that demonstrate realistic engineering decisions:

| RFC | Title | Status |
|-----|-------|--------|
| RFC-0001 | Adopt TypeScript for All New Frontend Projects | Accepted |
| RFC-0002 | Migrate from Jenkins to GitHub Actions | Accepted |
| RFC-0003 | Implement Feature Flags Using LaunchDarkly | Review |
| RFC-0004 | Adopt Trunk-Based Development | Draft |

After installing, try:

```bash
rfc list
rfc show 1
rfc show 4
rfc index
```

---

## Writing Good RFCs

The template includes these sections:

- **Summary** - One paragraph. What is being proposed and why.
- **Motivation** - The problem being solved. Be specific. Cite incidents, data, or pain points.
- **Detailed Design** - How it works. Enough detail that someone can evaluate the proposal.
- **Drawbacks** - Why we should not do this. Be honest about costs and risks.
- **Alternatives** - What else was considered and why it was not chosen.
- **Unresolved Questions** - What still needs to be figured out.

The Alternatives and Drawbacks sections are where RFCs succeed or fail as a tool for alignment.
A proposal with no drawbacks and no alternatives considered is not ready for review.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## License

MIT. See [LICENSE](LICENSE).
