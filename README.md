# Hugging Face Email Responder & News Sentiment Analyzer

Assignment 02: Introduction to Hugging Face. This repository contains two Dockerized projects built with Hugging Face Transformers.

| Task | Project | Model |
|------|---------|-------|
| 1 | Gmail AI Reply Assistant (Chrome extension + FastAPI) | `google/flan-t5-base` |
| 2 | Pakistan Business News Sentiment Analyzer | `ProsusAI/finbert` |

## Task 1: Gmail AI Reply Assistant

A Manifest V3 Chrome extension adds a **Suggest AI Reply** button inside Gmail. It reads the email you have open, sends the text to a FastAPI service, and shows a suggested reply in a panel.

```
Gmail tab -> content.js -> background.js -> FastAPI (/suggest-reply) -> Hugging Face model -> suggestion panel
```

- The extension only **suggests** a draft. It never sends email.
- The extension's service worker (`background.js`) makes the API call, which avoids cross-origin problems when calling `localhost` from Gmail.
- API endpoints: `GET /health`, `POST /suggest-reply`.

## Task 2: Pakistan Business News Sentiment Analyzer

Collects up to 30 unique business news items from **Tribune Business** and **Profit by Pakistan Today** (RSS feed first, HTML as fallback), classifies each with FinBERT as positive, negative or neutral, and reports the overall news tone.

Outputs (saved in `business-news-analyzer/output/`):
- `news_results.csv`: title, URL, source, description, sentiment, confidence
- `summary.json`: positive / negative / neutral counts and overall sentiment

> News sentiment shows the **tone of the news**. It is not a stock-market prediction or investment advice.

## Project structure

```
.
├── docker-compose.yml
├── README.md
├── email-responder/
│   ├── app.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── extension/
│       ├── manifest.json
│       ├── background.js
│       ├── content.js
│       └── styles.css
└── business-news-analyzer/
    ├── scraper.py
    ├── Dockerfile
    └── requirements.txt
```

## Requirements

- Ubuntu Linux (tested), Docker and Docker Compose
- Google Chrome (for the extension)
- Internet access (the first run downloads the models, about 1 GB for flan-t5-base and about 440 MB for FinBERT)

## Run Task 1 (Docker)

```bash
docker compose build email-api
docker compose up -d email-api
curl http://localhost:8000/health
```

Expected response:

```json
{"status":"ok","service":"email-responder"}
```

Test the reply API:

```bash
curl -X POST http://localhost:8000/suggest-reply \
  -H "Content-Type: application/json" \
  -d '{"email_text":"Hello, can we schedule a meeting next week to discuss the project?","tone":"professional"}'
```

The first startup can take several minutes while the model downloads. Wait for `Application startup complete.` in `docker compose logs -f email-api`.

### Load the Chrome extension

1. Open `chrome://extensions` and turn on **Developer mode**.
2. Click **Load unpacked** and select the `email-responder/extension` folder.
3. Open `https://mail.google.com`, press **F5**, and open an email.
4. Click **Suggest AI Reply** (bottom-right corner).

## Run Task 2 (Docker)

```bash
mkdir -p business-news-analyzer/output
docker compose build news-analyzer
docker compose --profile run-news run --rm news-analyzer
```

View the results:

```bash
cat business-news-analyzer/output/summary.json
column -s, -t < business-news-analyzer/output/news_results.csv | cut -c1-150 | head -n 10
```

## Run without Docker (optional)

Use Python 3.12 (PyTorch may not support newer versions yet):

```bash
cd email-responder
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

## Stop services

```bash
docker compose down
```

## Limitations

- Gmail's page structure can change. If the button cannot find the email text, update the `.a3s` selector in `content.js`.
- `flan-t5-base` is a small model, so replies are simple and should always be reviewed and edited by the user.
- FinBERT is trained on English financial text and may perform poorly on Urdu or mixed-language text.
- News websites may change their HTML or block automated requests. The scraper reports which source failed.
- The number of collected items can be below 30 if the sites provide fewer unique items.

## Privacy and responsible use

- Email content can be confidential. Use this tool only with your own emails and consent.
- Do not expose the API publicly without HTTPS, authentication and rate limiting.
- The scraper uses rate limiting and a clear User-Agent. Respect each website's terms and `robots.txt`.

## Technologies

Python, Hugging Face Transformers, FastAPI, Uvicorn, Chrome Extension (Manifest V3), Requests, BeautifulSoup, Docker, Docker Compose.

## Author

**Rakib Akram**
GitHub: [RakibAkram5](https://github.com/RakibAkram5)
