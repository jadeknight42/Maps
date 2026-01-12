import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from backend.models.database import (
    Company, Location, Contract, NewsArticle, NewsMention,
    CompanyLocation, get_session, init_db
)
from backend.services.geocoding import GeocodingService
from backend.services.news_ingest import NewsIngestionService
from backend.services.network_analyzer import CompanyNetworkAnalyzer
from datetime import datetime
import json
import re


class DataProcessor:
    def __init__(self, db_path='sqlite:///data/company_network.db'):
        init_db(db_path)
        self.session = get_session()
        self.geocoder = GeocodingService()
        self.news_service = NewsIngestionService()
        self.network_analyzer = CompanyNetworkAnalyzer()

    def extract_numeric_value(self, value_str: str) -> float:
        """Extract numeric value from contract value string."""
        if not value_str:
            return None

        # Remove dollar signs, commas, and extract numbers
        cleaned = re.sub(r'[^\d.]', '', value_str)
        try:
            return float(cleaned)
        except ValueError:
            return None

    def process_contract_data(self, contract_json_path: str):
        """
        Process scraped contract data and store in database.

        Args:
            contract_json_path: Path to JSON file from contract scraper
        """
        with open(contract_json_path, 'r') as f:
            data = json.load(f)

        for contract_data in data.get('contracts', []):
            # Get or create company
            company_name = contract_data.get('company')
            if not company_name:
                continue

            company = self.session.query(Company).filter_by(name=company_name).first()
            if not company:
                normalized = self.network_analyzer.normalize_company_name(company_name)
                company = Company(
                    name=company_name,
                    normalized_name=normalized
                )
                self.session.add(company)
                self.session.flush()

            # Get or create location
            location_str = contract_data.get('location')
            location = None

            if location_str:
                location = self.session.query(Location).filter_by(
                    raw_location=location_str
                ).first()

                if not location:
                    parsed = self.geocoder.parse_location(location_str)
                    coords = self.geocoder.geocode(location_str)

                    location = Location(
                        raw_location=location_str,
                        city=parsed.get('city'),
                        state=parsed.get('state'),
                        country=parsed.get('country', 'USA'),
                        latitude=coords[0] if coords else None,
                        longitude=coords[1] if coords else None,
                        geocoded_at=datetime.utcnow() if coords else None
                    )
                    self.session.add(location)
                    self.session.flush()

                    # Create company-location relationship
                    comp_loc = CompanyLocation(
                        company_id=company.id,
                        location_id=location.id,
                        location_type='contract_site'
                    )
                    self.session.add(comp_loc)

            # Create contract
            contract_num = contract_data.get('contract_number')
            if contract_num:
                existing = self.session.query(Contract).filter_by(
                    contract_number=contract_num
                ).first()
                if existing:
                    continue

            value_str = contract_data.get('contract_value')
            contract = Contract(
                company_id=company.id,
                location_id=location.id if location else None,
                contract_number=contract_num,
                contract_value=value_str,
                contract_value_numeric=self.extract_numeric_value(value_str),
                raw_text=contract_data.get('raw_text', ''),
                source_url=contract_data.get('source_url', ''),
                scraped_at=datetime.fromisoformat(
                    contract_data.get('scraped_at', datetime.utcnow().isoformat())
                )
            )
            self.session.add(contract)

            # Add to network analyzer
            self.network_analyzer.add_company(
                company_name,
                {'location': location_str, 'contract': contract_data}
            )

        self.session.commit()

    async def process_news_articles(self):
        """Fetch and process news articles."""
        articles = await self.news_service.ingest_all_feeds()

        # Get all known companies
        companies = self.session.query(Company).all()
        known_company_names = [c.name for c in companies]

        for article_data in articles:
            # Check if article already exists
            existing = self.session.query(NewsArticle).filter_by(
                url=article_data['url']
            ).first()
            if existing:
                continue

            # Process article for companies and relationships
            processed = self.news_service.process_article(
                article_data,
                known_company_names
            )

            # Create news article
            article = NewsArticle(
                title=processed['title'],
                url=processed['url'],
                content=processed['content'],
                published_at=processed['published_at'],
                source=processed['source']
            )
            self.session.add(article)
            self.session.flush()

            # Create mentions
            for company_name in processed['companies']:
                company = self.session.query(Company).filter_by(
                    name=company_name
                ).first()

                if not company:
                    normalized = self.network_analyzer.normalize_company_name(company_name)
                    company = Company(
                        name=company_name,
                        normalized_name=normalized
                    )
                    self.session.add(company)
                    self.session.flush()

                mention = NewsMention(
                    article_id=article.id,
                    company_id=company.id,
                    context=processed['content'][:500]
                )
                self.session.add(mention)

                # Add to network analyzer
                self.network_analyzer.add_company(
                    company_name,
                    {'news': article_data}
                )

            # Process relationships
            for rel in processed['relationships']:
                company1 = self.session.query(Company).filter_by(
                    name=rel['company1']
                ).first()
                company2 = self.session.query(Company).filter_by(
                    name=rel['company2']
                ).first()

                if company1 and company2:
                    self.network_analyzer.add_relationship(
                        rel['company1'],
                        rel['company2'],
                        rel['type'],
                        rel['context']
                    )

        self.session.commit()

    def get_geographic_data(self):
        """Get all companies with their geographic locations."""
        results = []

        companies = self.session.query(Company).all()
        for company in companies:
            for comp_loc in company.locations:
                location = comp_loc.location
                if location.latitude and location.longitude:
                    results.append({
                        'company': company.name,
                        'company_id': company.id,
                        'location': location.raw_location,
                        'latitude': location.latitude,
                        'longitude': location.longitude,
                        'contract_count': len(company.contracts),
                        'news_mentions': len(company.news_mentions)
                    })

        return results

    def get_network_data(self):
        """Get company network data."""
        # Rebuild network analyzer from database
        companies = self.session.query(Company).all()

        for company in companies:
            locations = [cl.location.raw_location for cl in company.locations]
            for loc in locations:
                self.network_analyzer.add_company(
                    company.name,
                    {'location': loc}
                )

        # Add relationships from news mentions
        articles = self.session.query(NewsArticle).all()
        for article in articles:
            mentioned_companies = [m.company.name for m in article.mentions]
            if len(mentioned_companies) >= 2:
                for i, c1 in enumerate(mentioned_companies):
                    for c2 in mentioned_companies[i+1:]:
                        self.network_analyzer.add_relationship(
                            c1, c2, 'mentioned_together',
                            f"Article: {article.title}"
                        )

        return self.network_analyzer.get_full_network()

    def close(self):
        """Close database session."""
        self.session.close()
