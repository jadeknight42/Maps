# Company Network Visualization

An interactive geographic visualization platform that maps companies, their contracts, and business relationships. The system ingests news data and contract information to build a comprehensive understanding of company networks and their geographic presence.

## Features

### Data Collection
- Scrapes contract award information from DoD contract pages
- Ingests news from multiple RSS feeds
- Extracts company mentions and relationships from news articles
- Handles date-based pagination and configurable date ranges
- Built-in retry logic and error handling

### Data Processing
- Geocoding service to convert locations to coordinates
- Company name normalization and deduplication
- Relationship extraction (partnerships, suppliers, competitors)
- Network graph analysis and community detection
- SQLite database for persistent storage

### Visualization
- Interactive geographic map with Leaflet.js
- Company network graph with D3.js force-directed layout
- Real-time filtering and search
- Detailed company information panels
- Relationship visualization with colored connections
- Statistical dashboards

## Installation

1. Install Python 3.7 or higher

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Initialize the database:
```bash
python run.py init-db
```

## Quick Start

Run the full data pipeline and start the server:

```bash
# Scrape contracts, ingest data, and fetch news
python run.py pipeline --days 7

# Start the web server
python run.py server
```

Then open your browser to: **http://localhost:8000**

## Usage

### Command Line Interface

The `run.py` script provides a unified interface for all operations:

#### 1. Scrape Contract Data

```bash
# Scrape last 7 days (default)
python run.py scrape --days 7

# Scrape specific date range
python run.py scrape --start-date 2024-01-01 --end-date 2024-01-31

# Custom output file
python run.py scrape --days 30 --output data/my_contracts.json
```

#### 2. Ingest Contracts into Database

```bash
python run.py ingest data/contracts.json
```

#### 3. Ingest News Articles

```bash
python run.py news
```

#### 4. Start the Web Server

```bash
# Default: http://0.0.0.0:8000
python run.py server

# Custom host and port
python run.py server --host localhost --port 8080
```

#### 5. Run Full Pipeline

Scrape contracts, ingest into database, and fetch news in one command:

```bash
python run.py pipeline --days 7
```

### Legacy Scraper

You can still use the original scraper script directly:

```bash
# Basic usage
python scrape_contracts.py

# Specific date range
python scrape_contracts.py --start-date 2024-01-01 --end-date 2024-01-31
```

## Web Interface

Once the server is running, access the web interface at `http://localhost:8000`

### Features:

1. **Geographic Map View**
   - Interactive map showing company locations
   - Color-coded markers based on contract activity
   - Click markers to see company details
   - Relationship lines connecting related companies

2. **Network Graph View**
   - Force-directed graph of company relationships
   - Node size represents contract volume
   - Different colors for relationship types
   - Interactive dragging and zooming

3. **Controls**
   - Search companies by name
   - Filter by specific company
   - Toggle between map and network views
   - Refresh data on demand
   - Ingest news with one click

4. **Statistics Dashboard**
   - Total companies tracked
   - Total contracts in database
   - News articles processed
   - Geographic locations mapped

### API Endpoints

The application exposes a REST API for programmatic access:

- `GET /api/companies` - List all companies
- `GET /api/companies/{id}` - Get detailed company info
- `GET /api/geographic-data` - Get companies with coordinates
- `GET /api/network` - Get company network graph
- `GET /api/statistics` - Get aggregate statistics
- `POST /api/ingest/contracts` - Trigger contract ingestion
- `POST /api/ingest/news` - Trigger news ingestion
- `GET /api/feeds` - List configured news feeds
- `POST /api/feeds` - Add a new news feed

API documentation available at: `http://localhost:8000/docs`

## Project Structure

```
Maps/
├── backend/
│   ├── models/
│   │   └── database.py          # SQLAlchemy ORM models
│   ├── services/
│   │   ├── geocoding.py         # Location to coordinates conversion
│   │   ├── news_ingest.py       # RSS feed parsing and news extraction
│   │   ├── network_analyzer.py  # Company relationship graph analysis
│   │   └── data_processor.py    # Main data processing pipeline
│   └── api.py                   # FastAPI web server
├── frontend/
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css        # Application styling
│   │   └── js/
│   │       └── app.js           # Frontend JavaScript application
│   └── index.html               # Main web interface
├── data/
│   ├── contracts.json           # Scraped contract data
│   └── company_network.db       # SQLite database
├── scrape_contracts.py          # Original contract scraper
├── run.py                       # Main CLI interface
├── requirements.txt             # Python dependencies
└── README.md
```

## Architecture

### Data Flow

1. **Data Collection**
   - Contract scraper fetches DoD awards data
   - News ingestion service monitors RSS feeds
   - Data stored in JSON format initially

2. **Data Processing**
   - Contracts and news parsed for company mentions
   - Geocoding service converts locations to coordinates
   - Network analyzer identifies company relationships
   - All data persisted to SQLite database

3. **Data Serving**
   - FastAPI backend exposes REST endpoints
   - Frontend fetches data via AJAX requests
   - Real-time updates via background tasks

4. **Visualization**
   - Leaflet.js renders geographic map
   - D3.js creates force-directed network graph
   - Interactive filtering and searching

### Key Components

- **Database Models**: SQLAlchemy ORM with relationships
- **Geocoding**: Uses Nominatim (OpenStreetMap) for geocoding
- **News Processing**: RSS parsing + relationship extraction
- **Network Analysis**: Graph algorithms for company connections
- **REST API**: FastAPI with async support
- **Frontend**: Vanilla JavaScript with Leaflet and D3.js

## Data Format

### Contract JSON Output

The script generates a JSON file with the following structure:

```json
{
  "scraped_at": "2024-01-08T12:00:00",
  "total_contracts": 150,
  "contracts": [
    {
      "source_url": "https://www.war.gov/News/Contracts/2024/01/08/",
      "raw_text": "Full contract award text...",
      "scraped_at": "2024-01-08T12:00:00",
      "company": "Example Corp",
      "contract_value": "$1.5 million",
      "location": "Arlington, VA",
      "contract_number": "W52P1J-24-D-0001"
    }
  ]
}
```

### Fields

- `scraped_at`: Timestamp when the data was scraped
- `total_contracts`: Total number of contracts in the file
- `contracts`: Array of contract objects
  - `source_url`: URL where the contract was found
  - `raw_text`: Complete text of the contract award
  - `scraped_at`: When this specific contract was scraped
  - `company`: Contractor company name (if found)
  - `contract_value`: Contract amount (if found)
  - `location`: Contract location (if found)
  - `contract_number`: Contract identifier (if found)

## Troubleshooting

### 403 Forbidden Errors

The website may block automated requests. The script includes:
- Proper browser headers to mimic real requests
- Delays between requests to be polite
- Retry logic for failed requests

If you continue to get 403 errors:
1. Increase delays between requests
2. Check if the website requires authentication
3. Verify the URL is correct

### No Contracts Found

If the scraper doesn't find any contracts:
1. Verify the website structure hasn't changed by visiting it in a browser
2. Check the console output for specific errors
3. You may need to update the parsing logic in `_extract_contract_from_element()` method

### Website Structure Changes

The scraper includes multiple parsing strategies to handle different HTML structures. If the website changes:
1. Inspect the website's HTML in your browser
2. Update the parsing logic in the `parse_contract_page()` method
3. Modify the regex patterns in `_extract_contract_from_element()` as needed

## Extending the Application

### Adding Custom News Sources

```python
from backend.services.news_ingest import NewsIngestionService

service = NewsIngestionService()
service.add_feed('https://example.com/rss')
```

Or via API:
```bash
curl -X POST http://localhost:8000/api/feeds \
  -H "Content-Type: application/json" \
  -d '{"feed_url": "https://example.com/rss"}'
```

### Querying the Database

```python
from backend.models.database import get_session, Company, Contract

session = get_session()

# Get all companies
companies = session.query(Company).all()

# Find companies with most contracts
top_companies = session.query(Company).join(Contract)\
    .group_by(Company.id)\
    .order_by(func.count(Contract.id).desc())\
    .limit(10).all()

session.close()
```

### Custom Analysis

```python
from backend.services.network_analyzer import CompanyNetworkAnalyzer

analyzer = CompanyNetworkAnalyzer()

# Add custom relationships
analyzer.add_company("Company A", {"location": "New York, NY"})
analyzer.add_company("Company B", {"location": "Boston, MA"})
analyzer.add_relationship("Company A", "Company B", "partnership", strength=0.8)

# Get network statistics
stats = analyzer.get_statistics()
print(stats)

# Find central companies
central = analyzer.find_central_companies(top_n=5)
print(central)
```

## Notes

- The script is respectful of the website and includes delays between requests
- Duplicate contracts are automatically removed
- All timestamps are in ISO 8601 format
- The raw_text field always contains the complete original text for reference

## License

This is a utility script for educational and research purposes. Please respect the website's terms of service and robots.txt when using this scraper.
