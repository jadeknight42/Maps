#!/usr/bin/env python3
"""
Company Network Visualization - Main Runner
"""

import sys
import os
import argparse
import asyncio

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def scrape_contracts(args):
    """Run the contract scraper."""
    from scrape_contracts import ContractScraper
    import json

    scraper = ContractScraper()

    if args.days:
        contracts = scraper.scrape_by_days_back(args.days)
    elif args.start_date and args.end_date:
        contracts = scraper.scrape_date_range(args.start_date, args.end_date)
    else:
        contracts = scraper.scrape_main_page()

    # Save to file
    output_file = args.output or 'data/contracts.json'
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    with open(output_file, 'w') as f:
        json.dump(contracts, f, indent=2)

    print(f"\nScraped {contracts['total_contracts']} contracts")
    print(f"Saved to: {output_file}")

    return output_file


def ingest_contracts(args):
    """Ingest scraped contracts into the database."""
    from backend.services.data_processor import DataProcessor

    processor = DataProcessor()
    processor.process_contract_data(args.file)
    processor.close()

    print(f"Successfully ingested contracts from {args.file}")


async def ingest_news(args):
    """Ingest news articles."""
    from backend.services.data_processor import DataProcessor

    processor = DataProcessor()
    await processor.process_news_articles()
    processor.close()

    print("Successfully ingested news articles")


def start_server(args):
    """Start the FastAPI server."""
    import uvicorn
    from backend.api import app

    print("\n" + "="*50)
    print("Company Network Visualization Server")
    print("="*50)
    print(f"\nServer starting on http://{args.host}:{args.port}")
    print("\nEndpoints:")
    print(f"  - Main UI: http://{args.host}:{args.port}/")
    print(f"  - API Docs: http://{args.host}:{args.port}/docs")
    print("\nPress Ctrl+C to stop the server")
    print("="*50 + "\n")

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level="info"
    )


def init_db(args):
    """Initialize the database."""
    from backend.models.database import init_db

    init_db()
    print("Database initialized successfully")


def full_pipeline(args):
    """Run the full data pipeline: scrape, ingest contracts, ingest news."""
    print("Starting full data pipeline...\n")

    # Step 1: Scrape contracts
    print("Step 1: Scraping contracts...")
    contracts_file = scrape_contracts(argparse.Namespace(
        days=args.days,
        start_date=None,
        end_date=None,
        output='data/contracts.json'
    ))

    # Step 2: Ingest contracts
    print("\nStep 2: Ingesting contracts into database...")
    ingest_contracts(argparse.Namespace(file=contracts_file))

    # Step 3: Ingest news
    print("\nStep 3: Ingesting news articles...")
    asyncio.run(ingest_news(argparse.Namespace()))

    print("\n✓ Pipeline completed successfully!")
    print("\nYou can now start the server with: python run.py server")


def main():
    parser = argparse.ArgumentParser(
        description='Company Network Visualization Tool'
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Scrape command
    scrape_parser = subparsers.add_parser('scrape', help='Scrape contract data')
    scrape_parser.add_argument('--days', type=int, help='Scrape last N days')
    scrape_parser.add_argument('--start-date', help='Start date (YYYY-MM-DD)')
    scrape_parser.add_argument('--end-date', help='End date (YYYY-MM-DD)')
    scrape_parser.add_argument('--output', help='Output file path')

    # Ingest contracts command
    ingest_parser = subparsers.add_parser('ingest', help='Ingest scraped contracts')
    ingest_parser.add_argument('file', help='JSON file to ingest')

    # Ingest news command
    news_parser = subparsers.add_parser('news', help='Ingest news articles')

    # Server command
    server_parser = subparsers.add_parser('server', help='Start the web server')
    server_parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    server_parser.add_argument('--port', type=int, default=8000, help='Port to bind to')

    # Init DB command
    init_parser = subparsers.add_parser('init-db', help='Initialize the database')

    # Full pipeline command
    pipeline_parser = subparsers.add_parser('pipeline', help='Run full data pipeline')
    pipeline_parser.add_argument('--days', type=int, default=7, help='Days to scrape')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Execute command
    if args.command == 'scrape':
        scrape_contracts(args)
    elif args.command == 'ingest':
        ingest_contracts(args)
    elif args.command == 'news':
        asyncio.run(ingest_news(args))
    elif args.command == 'server':
        start_server(args)
    elif args.command == 'init-db':
        init_db(args)
    elif args.command == 'pipeline':
        full_pipeline(args)


if __name__ == '__main__':
    main()
