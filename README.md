# Sonar - Perplexity-cli


A completely rebuilt, modern, robust Python command-line interface for interacting with the Perplexity AI API.

This project represents a Version 2.0 ground-up rewrite, replacing the legacy Go architecture with an extensible Python foundation using `Click`, `Pydantic v2`, `httpx`, and `Rich`.

## Features

- **Full API Coverage**: Exposes all parameters from the Perplexity API spec (including recency filters, thinking depth, search domains, etc.)
- **Sync & Background Jobs**: Query instantly or dispatch long-running jobs to the background
- **Rich Output**: Beautiful colored text, JSON, and paginated tables for job listings
- **Flexible Configuration**: Load settings from `sonar.toml`, environment variables, or CLI flags
- **Resilient Transport**: Exponential backoff retries for rate limits and server errors
- **Shell Completions**: Native support for Bash, Zsh, Fish, and PowerShell

## Installation

### From Source (Requires Python 3.10+)

```bash
git clone https://github.com/sonar-cli/sonar.git
cd sonar
pip install .
```

For isolated installations, using `pipx` is highly recommended:
```bash
pipx install .
```

## Quick Start

1. Get your API key from [Perplexity AI](https://www.perplexity.ai/settings/api).
2. Set your API key via environment variable:
   ```bash
   export SONAR_API_KEY="your-api-key"
   ```
3. Ask a question:
   ```bash
   sonar ask "What is the capital of France?"
   ```

## Configuration

Settings are resolved in the following priority (highest to lowest):
1. Command-line flags
2. Environment variables (`SONAR_*`)
3. Configuration file (`~/.config/sonar/sonar.toml` or `./sonar.toml`)

See the `sonar.toml.example` file for a full list of configuration options.

## Commands Overview

### `sonar ask` (Synchronous Chat)

```bash
# Basic query
sonar ask "Your question here"

# Use a specific engine and include citations
sonar ask --engine sonar-pro --sources "Complex research question"

# Pipe input
echo "What is machine learning?" | sonar ask
```

### `sonar background` (Asynchronous Jobs)

```bash
# Submit a job
sonar background submit "Long research question"

# List your jobs in a table
sonar background jobs --format table

# Fetch a specific job result
sonar background fetch <job_id>
```

### `sonar shell-setup` (Auto-completion)

```bash
# Generate completion for your shell (bash, zsh, fish, powershell)
sonar shell-setup zsh
```

## Documentation

For more detailed information, see the `docs/` directory:
- [Architecture](docs/architecture.md)
- [Commands](docs/commands.md)
- [Troubleshooting](docs/troubleshooting.md)
