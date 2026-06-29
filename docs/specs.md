# Perplexity CLI

## Tech stack

Go + Cobra + Viper

## Features

Cross-platform, easy to use CLI tool to use Perplexity search.
It fully implements the Perplexity API.
When no model is passed as parameter, the default model will be `sonar`.
Perplexity API keys can be passed via parameter or as the environmental variable `PERPLEXITY_API_KEY`.
By default (on all POST requests to `chat/completions` and on all GET requests to `async/chat/completions/{request_id}`), the output of the command is the API response message content (`response.choices[0].message.content`) as text. If the JSON response from the API is needed (can be piped with jq to extract necessary data) a flag can be passed. When the flag for JSON mode is not passed, a flag can be passed to add citations to the text: whenever citations are available (`response.citations`), the content of the message will have a list of citations appended to it.