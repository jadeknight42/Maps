#!/usr/bin/env python3
"""
Contract Awards Scraper
Scrapes contract awards from https://www.war.gov/News/Contracts/
and outputs a JSON file with all available information.
"""

import requests
from bs4 import BeautifulSoup
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import time
import sys
import argparse


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ContractScraper:
    """Scraper for DoD contract awards"""

    def __init__(self, base_url: str = "https://www.war.gov/News/Contracts/"):
        self.base_url = base_url
        self.session = requests.Session()
        # Use headers that mimic a real browser to avoid 403 errors
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        })
        self.contracts = []

    def fetch_page(self, url: str, max_retries: int = 3) -> Optional[str]:
        """Fetch a page with retries and error handling"""
        for attempt in range(max_retries):
            try:
                logger.info(f"Fetching: {url} (attempt {attempt + 1}/{max_retries})")
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response.text
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 403:
                    logger.error(f"Access forbidden (403). The website may be blocking automated requests.")
                    logger.info("Consider adding delays between requests or using a different approach.")
                elif e.response.status_code == 404:
                    logger.warning(f"Page not found (404): {url}")
                    return None
                logger.error(f"HTTP error: {e}")
            except requests.exceptions.RequestException as e:
                logger.error(f"Request failed: {e}")

            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 2
                logger.info(f"Waiting {wait_time} seconds before retry...")
                time.sleep(wait_time)

        return None

    def parse_contract_page(self, html: str, page_url: str) -> List[Dict]:
        """Parse contract awards from a page"""
        soup = BeautifulSoup(html, 'lxml')
        contracts = []

        # Try to find contract sections - this may need adjustment based on actual HTML structure
        # Common patterns for DoD contract pages:

        # Pattern 1: Look for article or div elements containing contract info
        contract_elements = soup.find_all(['article', 'div'], class_=lambda x: x and ('contract' in x.lower() or 'award' in x.lower()))

        if not contract_elements:
            # Pattern 2: Look for list items
            contract_elements = soup.find_all('li', class_=lambda x: x and 'contract' in x.lower())

        if not contract_elements:
            # Pattern 3: Look for sections with specific IDs
            content_area = soup.find(['div', 'main', 'article'], id=lambda x: x and ('content' in x.lower() or 'main' in x.lower()))
            if content_area:
                # Try to find individual contract blocks
                contract_elements = content_area.find_all(['div', 'section', 'article'])

        if not contract_elements:
            # Pattern 4: Try to parse the entire content area
            content_area = soup.find(['div', 'main'], class_=lambda x: x and 'content' in x.lower())
            if content_area:
                # Split by strong tags or headers that might indicate new contracts
                headers = content_area.find_all(['h2', 'h3', 'h4', 'strong'])
                for header in headers:
                    contract_data = self._extract_contract_from_element(header.parent if header.parent else header, page_url)
                    if contract_data:
                        contracts.append(contract_data)

        # Parse each contract element
        for element in contract_elements:
            contract_data = self._extract_contract_from_element(element, page_url)
            if contract_data:
                contracts.append(contract_data)

        # If no structured elements found, try to parse text blocks
        if not contracts:
            contracts = self._parse_text_blocks(soup, page_url)

        logger.info(f"Found {len(contracts)} contracts on page")
        return contracts

    def _extract_contract_from_element(self, element, page_url: str) -> Optional[Dict]:
        """Extract contract information from a single element"""
        try:
            text = element.get_text(separator=' ', strip=True)

            # Skip if too short to be a valid contract
            if len(text) < 50:
                return None

            contract = {
                'source_url': page_url,
                'raw_text': text,
                'scraped_at': datetime.now().isoformat()
            }

            # Try to extract structured information
            # These patterns may need adjustment based on actual content

            # Look for company name (often in bold or at the start)
            company_elem = element.find(['strong', 'b'])
            if company_elem:
                contract['company'] = company_elem.get_text(strip=True)

            # Look for contract value (amounts with $ signs)
            import re
            money_pattern = r'\$[\d,]+(?:\.\d{2})?(?:\s*(?:million|billion))?'
            money_matches = re.findall(money_pattern, text, re.IGNORECASE)
            if money_matches:
                contract['contract_value'] = money_matches[0]

            # Look for location information
            location_pattern = r'(?:in|at)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z]{2})'
            location_matches = re.findall(location_pattern, text)
            if location_matches:
                contract['location'] = location_matches[0]

            # Look for contract number
            contract_num_pattern = r'(?:Contract|Award|No\.?)\s*#?\s*([A-Z0-9\-]+)'
            contract_num_matches = re.findall(contract_num_pattern, text, re.IGNORECASE)
            if contract_num_matches:
                contract['contract_number'] = contract_num_matches[0]

            return contract

        except Exception as e:
            logger.warning(f"Error extracting contract data: {e}")
            return None

    def _parse_text_blocks(self, soup: BeautifulSoup, page_url: str) -> List[Dict]:
        """Parse contracts from text blocks when structured elements aren't found"""
        contracts = []

        # Get main content
        main_content = soup.find(['main', 'article', 'div'], id=lambda x: x and 'content' in str(x).lower())
        if not main_content:
            main_content = soup.find('body')

        if main_content:
            text = main_content.get_text(separator='\n', strip=True)

            # Split by double newlines or common separators
            blocks = [block.strip() for block in text.split('\n\n') if block.strip()]

            for block in blocks:
                if len(block) > 100:  # Likely a contract description
                    contract = {
                        'source_url': page_url,
                        'raw_text': block,
                        'scraped_at': datetime.now().isoformat()
                    }
                    contracts.append(contract)

        return contracts

    def scrape_by_date(self, date: datetime) -> List[Dict]:
        """Scrape contracts for a specific date"""
        # Common URL patterns for date-based contract pages:
        # Format 1: /News/Contracts/2024/01/08/
        # Format 2: /News/Contracts/Contract/Article/12345/
        # Format 3: /News/Contracts?date=2024-01-08

        date_str = date.strftime('%Y/%m/%d')
        url = f"{self.base_url.rstrip('/')}/{date_str}/"

        html = self.fetch_page(url)
        if html:
            return self.parse_contract_page(html, url)
        return []

    def scrape_main_page(self) -> List[Dict]:
        """Scrape the main contracts page"""
        html = self.fetch_page(self.base_url)
        if html:
            contracts = self.parse_contract_page(html, self.base_url)

            # Also try to find links to other date pages
            soup = BeautifulSoup(html, 'lxml')
            date_links = self._find_date_links(soup)

            logger.info(f"Found {len(date_links)} additional date pages")

            for link in date_links:
                logger.info(f"Scraping linked page: {link}")
                link_html = self.fetch_page(link)
                if link_html:
                    contracts.extend(self.parse_contract_page(link_html, link))
                time.sleep(1)  # Be polite with requests

            return contracts
        return []

    def _find_date_links(self, soup: BeautifulSoup) -> List[str]:
        """Find links to other contract date pages"""
        links = []

        # Look for archive links, date links, etc.
        for link in soup.find_all('a', href=True):
            href = link['href']
            # Check if it looks like a date-based URL
            if any(pattern in href.lower() for pattern in ['/contract', '/award', '/news']):
                if href.startswith('http'):
                    full_url = href
                elif href.startswith('/'):
                    base = self.base_url.rstrip('/').rsplit('/', 2)[0]
                    full_url = base + href
                else:
                    full_url = self.base_url.rstrip('/') + '/' + href

                if full_url not in links and full_url != self.base_url:
                    links.append(full_url)

        return links[:50]  # Limit to avoid scraping too many pages

    def scrape_date_range(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Scrape contracts for a date range"""
        all_contracts = []
        current_date = start_date

        while current_date <= end_date:
            logger.info(f"Scraping contracts for {current_date.strftime('%Y-%m-%d')}")
            contracts = self.scrape_by_date(current_date)
            all_contracts.extend(contracts)
            current_date += timedelta(days=1)
            time.sleep(1)  # Be polite with requests

        return all_contracts

    def save_to_json(self, contracts: List[Dict], output_file: str):
        """Save contracts to JSON file"""
        output_data = {
            'scraped_at': datetime.now().isoformat(),
            'total_contracts': len(contracts),
            'contracts': contracts
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Saved {len(contracts)} contracts to {output_file}")


def main():
    parser = argparse.ArgumentParser(description='Scrape DoD contract awards')
    parser.add_argument('--output', '-o', default='contract_awards.json',
                        help='Output JSON file (default: contract_awards.json)')
    parser.add_argument('--start-date', help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end-date', help='End date (YYYY-MM-DD)')
    parser.add_argument('--days-back', type=int, default=7,
                        help='Number of days to scrape back from today (default: 7)')
    parser.add_argument('--url', default='https://www.war.gov/News/Contracts/',
                        help='Base URL to scrape (default: https://www.war.gov/News/Contracts/)')

    args = parser.parse_args()

    scraper = ContractScraper(base_url=args.url)

    if args.start_date and args.end_date:
        # Scrape date range
        start = datetime.strptime(args.start_date, '%Y-%m-%d')
        end = datetime.strptime(args.end_date, '%Y-%m-%d')
        contracts = scraper.scrape_date_range(start, end)
    elif args.start_date:
        # Scrape from start date to today
        start = datetime.strptime(args.start_date, '%Y-%m-%d')
        end = datetime.now()
        contracts = scraper.scrape_date_range(start, end)
    else:
        # Default: scrape main page and recent dates
        logger.info("Scraping main page and recent contract awards...")
        contracts = scraper.scrape_main_page()

        # Also try recent dates
        end_date = datetime.now()
        start_date = end_date - timedelta(days=args.days_back)
        logger.info(f"Also scraping date range: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
        contracts.extend(scraper.scrape_date_range(start_date, end_date))

    # Remove duplicates based on raw_text
    seen = set()
    unique_contracts = []
    for contract in contracts:
        text_key = contract.get('raw_text', '')[:100]  # Use first 100 chars as key
        if text_key not in seen:
            seen.add(text_key)
            unique_contracts.append(contract)

    logger.info(f"Total unique contracts found: {len(unique_contracts)}")

    if unique_contracts:
        scraper.save_to_json(unique_contracts, args.output)
        logger.info(f"Successfully saved contracts to {args.output}")
    else:
        logger.warning("No contracts found. The website structure may have changed or access is blocked.")
        logger.info("You may need to:")
        logger.info("1. Check if the URL is correct")
        logger.info("2. Inspect the website manually to update the parsing logic")
        logger.info("3. Use additional authentication or access methods")
        sys.exit(1)


if __name__ == '__main__':
    main()
