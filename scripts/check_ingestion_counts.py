#!/usr/bin/env python3
"""
Log how many items were ingested per source. Highlights scale_research to verify
page scraping (or Playwright) is working. Run from project root:

  python scripts/check_ingestion_counts.py

Optional env:
  USE_PLAYWRIGHT_FOR_PAGES=1  — use Playwright for page_url sources (e.g. Scale).
"""

import os
import sys
from collections import Counter

# Project root
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.ingestion import ingest_from_registry


def main():
    print("Running ingestion (this may take a moment)...")
    items = ingest_from_registry(
        arxiv_max_per_source=30,
        linkedin_max=20,
        twitter_max=15,
    )
    counts = Counter(item.source_id for item in items)

    print(f"\nTotal ingested: {len(items)}")
    print("\nPer-source counts:")
    for source_id in sorted(counts.keys()):
        n = counts[source_id]
        marker = "  <-- Scale Research (page_url)" if source_id == "scale_research" else ""
        print(f"  {source_id}: {n}{marker}")

    scale_count = counts.get("scale_research", 0)
    if scale_count == 0:
        print("\n⚠️  scale_research has 0 items. The listing page may be JS-rendered.")
        print("   Try: USE_PLAYWRIGHT_FOR_PAGES=1 python scripts/check_ingestion_counts.py")
    elif scale_count < 5:
        print(f"\n⚠️  scale_research has only {scale_count} item(s); consider USE_PLAYWRIGHT_FOR_PAGES=1 for more.")
    else:
        print(f"\n✓ scale_research: {scale_count} items fetched.")


if __name__ == "__main__":
    main()
