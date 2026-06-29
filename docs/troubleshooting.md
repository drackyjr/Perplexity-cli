# Troubleshooting

## API Key Missing
**Error:** `CredentialMissing: No API key found.`
**Solution:** Set the `SONAR_API_KEY` environment variable, use the `--api-key` flag, or configure it in `~/.config/sonar/sonar.toml`.

## 401 Authentication Failed
**Error:** `Authentication failed — verify your API key is correct and active.`
**Solution:** Your API key is invalid or has been revoked. Generate a new one in the Perplexity dashboard.

## 429 Rate Limit
**Error:** `Rate limit exceeded — pause briefly before retrying.`
**Solution:** You are sending requests too quickly. Sonar has built-in exponential backoff, but sustained traffic will trigger this.

## Invalid Format
If you request `--format table` on `sonar ask`, it will default back to `text` because `table` is only supported for `sonar background jobs`.
