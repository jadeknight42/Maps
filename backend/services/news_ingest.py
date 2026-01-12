import feedparser
import aiohttp
import asyncio
from datetime import datetime
from typing import List, Dict
import re
from bs4 import BeautifulSoup


class NewsIngestionService:
    def __init__(self):
        self.feeds = [
            'https://news.google.com/rss/search?q=defense+contracts',
            'https://news.google.com/rss/search?q=business+partnerships',
            'https://news.google.com/rss/search?q=mergers+acquisitions',
            'https://news.google.com/rss/search?q=supply+chain',
        ]

    def add_feed(self, feed_url: str):
        """Add a new RSS feed to monitor."""
        if feed_url not in self.feeds:
            self.feeds.append(feed_url)

    def parse_rss_feed(self, feed_url: str) -> List[Dict]:
        """
        Parse an RSS feed and extract articles.

        Args:
            feed_url: URL of the RSS feed

        Returns:
            List of article dictionaries
        """
        try:
            feed = feedparser.parse(feed_url)
            articles = []

            for entry in feed.entries:
                article = {
                    'title': entry.get('title', ''),
                    'url': entry.get('link', ''),
                    'content': entry.get('summary', entry.get('description', '')),
                    'published_at': self._parse_date(entry.get('published', '')),
                    'source': feed.feed.get('title', feed_url),
                }
                articles.append(article)

            return articles

        except Exception as e:
            print(f"Error parsing feed {feed_url}: {e}")
            return []

    def _parse_date(self, date_string: str) -> datetime:
        """Parse various date formats into datetime."""
        if not date_string:
            return datetime.utcnow()

        try:
            from dateutil import parser
            return parser.parse(date_string)
        except:
            return datetime.utcnow()

    async def fetch_article_content(self, url: str) -> str:
        """
        Fetch full article content from URL.

        Args:
            url: Article URL

        Returns:
            Article text content
        """
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
                async with session.get(url, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        html = await response.text()
                        return self._extract_text_from_html(html)
                    return ""
        except Exception as e:
            print(f"Error fetching article {url}: {e}")
            return ""

    def _extract_text_from_html(self, html: str) -> str:
        """Extract text content from HTML."""
        soup = BeautifulSoup(html, 'html.parser')

        # Remove script and style elements
        for script in soup(['script', 'style', 'nav', 'footer', 'header']):
            script.decompose()

        # Get text
        text = soup.get_text(separator=' ', strip=True)

        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)

        return text

    def extract_companies(self, text: str, known_companies: List[str] = None) -> List[str]:
        """
        Extract company mentions from text.

        Args:
            text: Text to analyze
            known_companies: List of known company names to look for

        Returns:
            List of company names found in text
        """
        found_companies = []

        if known_companies:
            # Look for exact matches of known companies
            for company in known_companies:
                # Case-insensitive search with word boundaries
                pattern = r'\b' + re.escape(company) + r'\b'
                if re.search(pattern, text, re.IGNORECASE):
                    found_companies.append(company)

        # Also look for potential company names (capitalized words/phrases)
        # This is a simple heuristic - could be improved with NER
        potential_companies = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Inc|Corp|Corporation|LLC|Ltd|Co)\b', text)
        found_companies.extend(potential_companies)

        return list(set(found_companies))

    def extract_relationships(self, text: str, companies: List[str]) -> List[Dict]:
        """
        Extract relationships between companies from text.

        Args:
            text: Text to analyze
            companies: List of companies mentioned in the text

        Returns:
            List of relationship dictionaries
        """
        relationships = []

        # Relationship keywords
        partnership_keywords = ['partnership', 'partner', 'collaborate', 'collaboration', 'joint venture']
        supplier_keywords = ['supplier', 'supply', 'vendor', 'contract', 'awarded']
        acquisition_keywords = ['acquire', 'acquisition', 'merger', 'bought', 'purchased']
        competitor_keywords = ['compete', 'competitor', 'rival', 'versus', 'vs']

        # Look for companies mentioned together
        for i, company1 in enumerate(companies):
            for company2 in companies[i+1:]:
                # Find sentences mentioning both companies
                sentences = text.split('.')
                for sentence in sentences:
                    if company1 in sentence and company2 in sentence:
                        # Determine relationship type
                        rel_type = 'mentioned_together'
                        sentence_lower = sentence.lower()

                        if any(kw in sentence_lower for kw in partnership_keywords):
                            rel_type = 'partnership'
                        elif any(kw in sentence_lower for kw in supplier_keywords):
                            rel_type = 'supplier'
                        elif any(kw in sentence_lower for kw in acquisition_keywords):
                            rel_type = 'acquisition'
                        elif any(kw in sentence_lower for kw in competitor_keywords):
                            rel_type = 'competitor'

                        relationships.append({
                            'company1': company1,
                            'company2': company2,
                            'type': rel_type,
                            'context': sentence.strip()
                        })

        return relationships

    async def ingest_all_feeds(self) -> List[Dict]:
        """
        Ingest articles from all configured RSS feeds.

        Returns:
            List of articles with metadata
        """
        all_articles = []

        for feed_url in self.feeds:
            articles = self.parse_rss_feed(feed_url)
            all_articles.extend(articles)

        return all_articles

    def process_article(self, article: Dict, known_companies: List[str] = None) -> Dict:
        """
        Process an article to extract companies and relationships.

        Args:
            article: Article dictionary
            known_companies: List of known company names

        Returns:
            Enhanced article dictionary with extracted data
        """
        text = f"{article['title']} {article['content']}"

        # Extract companies
        companies = self.extract_companies(text, known_companies)
        article['companies'] = companies

        # Extract relationships
        relationships = self.extract_relationships(text, companies)
        article['relationships'] = relationships

        return article
