from competitor_analysis.config import Company, ToolConfig, default_config
from competitor_analysis.scraper import CompetitorMatch, ProductSeed, write_csv, write_html


def test_default_config_includes_requested_competitors():
    config = default_config()
    names = {company.name for company in config.competitors}
    assert config.home.name == "Home Depot Canada"
    assert {"RONA", "Canadian Tire", "Amazon Canada"}.issubset(names)


def test_report_writers_create_expected_columns(tmp_path):
    seed = ProductSeed(sku="123", title="Sample Drill", source_url="https://www.homedepot.ca/product/sample/123", query="Sample Drill")
    matches = [
        CompetitorMatch(
            competitor="RONA",
            domain="rona.ca",
            query="Sample Drill",
            url="https://www.rona.ca/product/sample",
            title="Sample Drill - RONA",
            confidence="medium",
            notes="Found via test",
        )
    ]

    csv_path = tmp_path / "report.csv"
    html_path = tmp_path / "report.html"
    write_csv(csv_path, seed, matches)
    write_html(html_path, seed, matches)

    csv_text = csv_path.read_text(encoding="utf-8")
    html_text = html_path.read_text(encoding="utf-8")

    assert "input_sku,home_title,home_url,competitor,domain,match_url,match_title,confidence,notes" in csv_text
    assert "Sample Drill - RONA" in csv_text
    assert "Competitor report for 123" in html_text
    assert "Open match" in html_text
