#!/usr/bin/env python3
"""Scrapy helper: extract quotes to XML (offline fixture by default)."""

from __future__ import annotations

import argparse
from pathlib import Path

import scrapy
from scrapy.crawler import CrawlerProcess


def default_source() -> str:
    fixture = Path(__file__).resolve().parents[3] / "data" / "fixtures" / "scrapy" / "page1.html"
    return fixture.resolve().as_uri()


class QuotesSpider(scrapy.Spider):
    name = "quotes"

    def __init__(self, source: str, **kwargs):
        super().__init__(**kwargs)
        self.start_urls = [source]

    def parse(self, response):
        for quote in response.css("div.quote"):
            yield {
                "author": quote.xpath("span/small/text()").get(),
                "text": quote.css("span.text::text").get(),
            }
        next_page = response.css('li.next a::attr("href")').get()
        if next_page:
            yield response.follow(next_page, self.parse)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export quotes to XML")
    parser.add_argument("output_pos", nargs="?", help="Output XML path (positional compatibility)")
    parser.add_argument("--output", dest="output_opt", help="Output XML path")
    parser.add_argument("--source", default=default_source(), help="Start URL or file:// fixture")
    parser.add_argument("--log-level", default="WARNING", help="Scrapy log level")
    args = parser.parse_args()

    output_file = args.output_opt or args.output_pos or "output.xml"
    process = CrawlerProcess(
        settings={
            "FEEDS": {output_file: {"format": "xml", "overwrite": True}},
            "LOG_LEVEL": args.log_level,
        }
    )
    process.crawl(QuotesSpider, source=args.source)
    process.start()
    print(f"✅ Saved to: {output_file}")
