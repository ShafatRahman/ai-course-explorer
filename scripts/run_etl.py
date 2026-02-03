#!/usr/bin/env python3
"""
Script to run the ETL pipeline.

Usage:
    python scripts/run_etl.py                    # Run full pipeline
    python scripts/run_etl.py --test             # Run with limits for testing
    python scripts/run_etl.py --cab-only         # Only scrape CAB
    python scripts/run_etl.py --bulletin-only    # Only scrape Bulletin
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.etl import ETLPipeline


def main():
    parser = argparse.ArgumentParser(description="Run the course data ETL pipeline")
    parser.add_argument('--test', action='store_true', help="Run with limited data for testing")
    parser.add_argument('--cab-only', action='store_true', help="Only scrape CAB")
    parser.add_argument('--bulletin-only', action='store_true', help="Only scrape Bulletin")
    parser.add_argument('--max-cab-depts', type=int, default=None, help="Limit CAB departments")
    parser.add_argument('--max-bulletin-concs', type=int, default=None, help="Limit Bulletin concentrations")
    parser.add_argument('--output', type=str, default=None, help="Output file path")
    parser.add_argument('-v', '--verbose', action='store_true', help="Verbose logging")

    args = parser.parse_args()

    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Determine scraping options
    scrape_cab = not args.bulletin_only
    scrape_bulletin = not args.cab_only

    # Set limits
    max_cab_depts = args.max_cab_depts
    max_bulletin_concs = args.max_bulletin_concs

    if args.test:
        max_cab_depts = max_cab_depts or 3
        max_bulletin_concs = max_bulletin_concs or 5

    # Create pipeline
    output_path = Path(args.output) if args.output else None
    pipeline = ETLPipeline(output_path=output_path)

    # Run pipeline
    print("Starting ETL pipeline...")
    print(f"  Scrape CAB: {scrape_cab}")
    print(f"  Scrape Bulletin: {scrape_bulletin}")
    if max_cab_depts:
        print(f"  CAB departments limit: {max_cab_depts}")
    if max_bulletin_concs:
        print(f"  Bulletin concentrations limit: {max_bulletin_concs}")

    courses = asyncio.run(pipeline.run(
        scrape_cab=scrape_cab,
        scrape_bulletin=scrape_bulletin,
        max_cab_departments=max_cab_depts,
        max_bulletin_concentrations=max_bulletin_concs
    ))

    print(f"\nPipeline complete!")
    print(f"Total courses: {len(courses)}")

    # Show statistics
    cab_count = sum(1 for c in courses if c['source'] == 'CAB')
    bulletin_count = sum(1 for c in courses if c['source'] == 'Bulletin')
    both_count = sum(1 for c in courses if c['source'] == 'Both')

    print(f"\nSource breakdown:")
    print(f"  CAB only: {cab_count}")
    print(f"  Bulletin only: {bulletin_count}")
    print(f"  Both sources: {both_count}")

    # Show departments
    departments = set(c['department'] for c in courses)
    print(f"\nDepartments: {len(departments)}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
