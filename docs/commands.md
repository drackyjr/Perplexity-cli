# Sonar Commands

## Global Options

Available on all commands:
- `--api-key` — Perplexity API key
- `--config` — Path to TOML config file
- `--verbose` — Enable debug logging
- `--format` — Output format (`text`, `json`, `table`)
- `--no-color` — Disable colors

## sonar ask

Send a synchronous chat query.

**Flags:**
- `--engine`: Inference engine (e.g., `sonar`, `sonar-pro`)
- `--persona`: System prompt for context
- `--creativity`: Randomness (0.0 - 2.0)
- `--limit`: Max tokens
- `--scope`: Search mode (`web`, `academic`)
- `--sources`: Append citations
- `--with-images`: Return images
- `--suggest`: Return related questions
- `--domain-filter`: Restrict to domain (repeatable)
- `--recency`: Search recency (e.g. `day`, `week`)
- `--no-search`: Disable search completely

## sonar background submit

Creates an async background job. Accepts all flags from `ask` except `--sources`.

## sonar background jobs

Lists existing background jobs.

**Flags:**
- `--count`: Limit (default 20)
- `--cursor`: Pagination token

## sonar background fetch

Fetch the result of a specific background job. Requires `<job_id>`.

## sonar shell-setup

Generates completion scripts. Requires `<shell>` (bash, zsh, fish, powershell).
