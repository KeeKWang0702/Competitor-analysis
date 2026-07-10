# Competitor Analysis Tool

A command-line prototype that accepts a Home Depot SKU, resolves the Home Depot product, searches configured competitor websites for the same or similar product, and writes competitor URLs into CSV and optional HTML reports.

## What it does

1. Searches the configured home company, Home Depot Canada by default, for the input SKU.
2. Uses the resolved product title as the competitor search query when possible.
3. Searches each configured competitor domain using a site-restricted web search.
4. Writes a table with the input SKU, Home Depot source URL, competitor name, competitor URL, match title, confidence, and notes.

> Note: This prototype uses public web pages and search results. Retail websites can block automation or change markup, so production usage should add approved retailer APIs, proxy/rate-limit controls, and human review for match quality.

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Run

```bash
competitor-analysis 1001234567 --output reports/sku-1001234567.csv --html reports/sku-1001234567.html
```

Or run without installing:

```bash
python -m competitor_analysis.cli 1001234567 --output competitor_report.csv --html competitor_report.html
```

## Configure companies

Copy `config.example.json` and edit the home company or competitor list:

```bash
cp config.example.json my-companies.json
python -m competitor_analysis.cli 1001234567 --config my-companies.json --output report.csv
```

Each competitor needs a display `name`, a `domain` used for site-restricted matching, and can include a `search_url` for future direct-site search integrations.

## Report columns

| Column | Description |
| --- | --- |
| `input_sku` | SKU entered by the user. |
| `home_title` | Home Depot product title, or the SKU if the page could not be resolved. |
| `home_url` | Home Depot product or search URL used as the seed. |
| `competitor` | Configured competitor name. |
| `domain` | Competitor domain searched. |
| `match_url` | Best candidate URL found. |
| `match_title` | Search-result title for the candidate URL. |
| `confidence` | `medium` when a candidate URL is found; `none` when no candidate is found. |
| `notes` | How the result was found or why it failed. |

## Next production enhancements

- Add retailer-specific connectors for RONA, Canadian Tire, Amazon Canada, and other competitors.
- Extract UPC, MPN/model number, brand, dimensions, and price for stronger matching.
- Add a review workflow so users can accept, reject, or override suggested matches.
- Schedule recurring SKU batches and store historical competitor URLs and prices in a database.
