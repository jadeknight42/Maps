# Federal Spending Geographic Visualization

A comprehensive Python toolkit for scraping, analyzing, and visualizing federal spending data on geographic maps. Combines DoD contract scraping with USA Spending API integration and GeoPandas visualization.

## Overview

This project provides three main capabilities:

1. **Contract Scraping**: Scrape DoD contract awards from https://www.war.gov/News/Contracts/
2. **USA Spending API Integration**: Fetch comprehensive federal spending data by geography
3. **Geographic Visualization**: Create heat maps, choropleth maps, and symbol-based visualizations with proper Alaska/Hawaii positioning

## Features

### DoD Contract Scraper (`scrape_contracts.py`)
- Scrapes contract award information from DoD contract pages
- Handles date-based pagination
- Extracts structured information including company names, values, locations, contract numbers
- Outputs clean JSON format with retry logic and error handling
- Configurable date ranges and duplicate removal

### USA Spending API Mapper (`usaspending_mapper.py`)
- **Geographic Heat Maps**: Choropleth maps showing spending intensity by state/county
- **Multi-Category Symbols**: Different markers for contracts, grants, loans, direct payments
- **Heat Map + Symbol Overlay**: Combined visualizations showing aggregate spending with individual awards
- **Alaska/Hawaii Positioning**: Proper geometric transformations for clean US map visualization
- **Flexible Time Ranges**: Query spending data for any date range
- **Award Type Filtering**: Filter by contracts, grants, loans, assistance programs
- **High-Quality Exports**: PNG, PDF, SVG output at publication quality (300 DPI)
- **Interactive HTML Maps**: Optional Folium integration for web-based visualizations
- **Caching System**: Reduces API calls and speeds up repeated visualizations
- **Custom Color Schemes**: Support for all matplotlib colormaps

### Geocoding Helper (`geocoding_helper.py`)
- Convert addresses and locations to lat/lon coordinates
- State center coordinates for all US states and territories
- OpenStreetMap Nominatim integration (free, no API key required)
- Smart parsing of "City, State" format
- Batch geocoding with rate limiting
- Local cache to avoid repeated API calls

## Installation

1. Install Python 3.8 or higher

2. Install dependencies:
```bash
pip install -r requirements.txt
```

For geospatial features, you may need to install GDAL and other system libraries:

**Ubuntu/Debian:**
```bash
sudo apt-get install gdal-bin libgdal-dev libspatialindex-dev
```

**macOS (using Homebrew):**
```bash
brew install gdal spatialindex
```

**Windows:**
- Use conda: `conda install -c conda-forge geopandas`

## Quick Start

### 1. Create Your First Spending Heat Map

```python
from usaspending_mapper import USASpendingMapper

mapper = USASpendingMapper()

# Fetch and visualize state-level spending
data = mapper.fetch_spending_by_geography(
    geo_layer='state',
    start_date='2024-01-01',
    end_date='2024-12-31'
)

mapper.create_choropleth_map(
    spending_data=data,
    output_file='spending_heatmap.png',
    title='Federal Spending by State (2024)'
)
```

### 2. Run Example Visualizations

```bash
python example_visualizations.py
```

This will create multiple example maps in the `outputs/` directory demonstrating different visualization techniques.

### 3. Scrape DoD Contracts

```bash
python scrape_contracts.py --days-back 30
```

## Usage Guide

### USA Spending API Visualization

#### Basic State Heat Map

Create a choropleth map showing spending by state:

```python
from usaspending_mapper import USASpendingMapper

mapper = USASpendingMapper()

# Fetch data
spending_data = mapper.fetch_spending_by_geography(
    geo_layer='state',
    start_date='2024-01-01',
    end_date='2024-12-31',
    scope='place_of_performance'  # or 'recipient_location'
)

# Create heat map
mapper.create_choropleth_map(
    spending_data=spending_data,
    output_file='state_heatmap.png',
    title='Federal Spending by State',
    colormap='YlOrRd'  # Yellow-Orange-Red gradient
)
```

#### Filter by Award Type

Visualize only specific types of spending:

```python
# Contracts only
contracts = mapper.fetch_spending_by_geography(
    geo_layer='state',
    award_type_codes=['A', 'B', 'C', 'D']  # Contract types
)

# Grants only
grants = mapper.fetch_spending_by_geography(
    geo_layer='state',
    award_type_codes=['02', '03', '04', '05']  # Grant types
)

# Loans only
loans = mapper.fetch_spending_by_geography(
    geo_layer='state',
    award_type_codes=['07', '08']  # Loan types
)
```

#### Award Type Codes

- **Contracts**: `A` (BPA Call), `B` (Purchase Order), `C` (Delivery Order), `D` (Definitive Contract)
- **Grants**: `02` (Block Grant), `03` (Formula Grant), `04` (Project Grant), `05` (Cooperative Agreement)
- **Loans**: `07` (Direct Loan), `08` (Guaranteed Loan)
- **Direct Payments**: `06`, `10`
- **Other**: `09` (Insurance), `11` (Other)

#### County-Level Detail

For more granular visualization:

```python
county_data = mapper.fetch_spending_by_geography(
    geo_layer='county',
    start_date='2024-01-01',
    end_date='2024-12-31'
)
```

**Note**: County-level visualization requires US county shapefiles (not included).

#### Symbol Maps with Categories

Create maps showing individual awards with different symbols:

```python
# Sample award data (with lat/lon coordinates)
awards = [
    {'lat': 38.9072, 'lon': -77.0369, 'category': 'contracts', 'amount': 5000000},
    {'lat': 37.7749, 'lon': -122.4194, 'category': 'grants', 'amount': 2000000},
    {'lat': 41.8781, 'lon': -87.6298, 'category': 'loans', 'amount': 1000000},
]

mapper.create_symbol_map(
    awards_data=awards,
    output_file='symbol_map.png',
    title='Federal Awards by Category'
)
```

**Symbol Legend:**
- **Contracts**: Blue Square (⬛)
- **Grants**: Green Circle (●)
- **Loans**: Purple Triangle (▲)
- **Direct Payments**: Orange Diamond (◆)
- **Other**: Yellow-green Inverted Triangle (▼)

#### Combined Heat Map + Symbols

Overlay individual awards on top of state-level aggregates:

```python
mapper.create_combined_heatmap(
    spending_data=state_spending_data,
    awards_data=individual_awards,
    output_file='combined_map.png',
    title='Federal Spending with Major Awards Highlighted'
)
```

#### Custom Color Schemes

Use different matplotlib colormaps:

```python
# Blue gradient for contracts
mapper.create_choropleth_map(data, colormap='Blues')

# Green gradient for environmental spending
mapper.create_choropleth_map(data, colormap='Greens')

# Red-purple for diversity
mapper.create_choropleth_map(data, colormap='RdPu')

# Perceptually uniform (recommended)
mapper.create_choropleth_map(data, colormap='viridis')
```

**Popular colormaps**: `YlOrRd`, `Blues`, `Greens`, `Reds`, `Purples`, `viridis`, `plasma`, `inferno`, `magma`

#### Interactive HTML Maps

Generate interactive web maps:

```python
mapper.create_interactive_map(
    spending_data=data,
    output_file='interactive_map.html'
)
```

Open `interactive_map.html` in a web browser for pan/zoom/click functionality.

### Geocoding Addresses

Convert locations to coordinates for mapping:

```python
from geocoding_helper import Geocoder

geocoder = Geocoder()

# Geocode a state
coords = geocoder.geocode_state("California")
# Returns: (36.116203, -119.681564)

# Geocode a city
coords = geocoder.geocode_city_state("San Francisco", "CA")
# Returns: (37.7749, -122.4194)

# Parse various formats
coords = geocoder.parse_and_geocode("Seattle, WA")
coords = geocoder.parse_and_geocode("Texas")
coords = geocoder.parse_and_geocode("NY")

# Batch geocode multiple locations
locations = ["New York, NY", "Los Angeles, CA", "Chicago, IL"]
results = geocoder.batch_geocode(locations, delay=1.0)
```

### Contract Scraper Usage

#### Basic Usage

Scrape the main page and the last 7 days:
```bash
python scrape_contracts.py
```

This will create a `contract_awards.json` file with all found contracts.

### Custom Output File

```bash
python scrape_contracts.py --output my_contracts.json
```

### Scrape Specific Date Range

```bash
python scrape_contracts.py --start-date 2024-01-01 --end-date 2024-01-31
```

### Scrape Last N Days

```bash
python scrape_contracts.py --days-back 30
```

### Custom URL

```bash
python scrape_contracts.py --url https://www.defense.gov/News/Contracts/
```

### All Options

```bash
python scrape_contracts.py \
  --output contracts.json \
  --start-date 2024-01-01 \
  --end-date 2024-01-31 \
  --url https://www.war.gov/News/Contracts/
```

## Command Line Options

- `--output`, `-o`: Output JSON file path (default: `contract_awards.json`)
- `--start-date`: Start date in YYYY-MM-DD format
- `--end-date`: End date in YYYY-MM-DD format
- `--days-back`: Number of days to scrape back from today (default: 7)
- `--url`: Base URL to scrape (default: `https://www.war.gov/News/Contracts/`)

## Output Format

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

## Using the Data

The JSON output can be used by other programs:

### Python Example

```python
import json

# Load the contract data
with open('contract_awards.json', 'r') as f:
    data = json.load(f)

# Access contracts
for contract in data['contracts']:
    print(f"Company: {contract.get('company', 'N/A')}")
    print(f"Value: {contract.get('contract_value', 'N/A')}")
    print(f"Text: {contract['raw_text'][:100]}...")
    print("-" * 80)
```

### JavaScript Example

```javascript
const fs = require('fs');

// Load the contract data
const data = JSON.parse(fs.readFileSync('contract_awards.json', 'utf8'));

// Access contracts
data.contracts.forEach(contract => {
  console.log(`Company: ${contract.company || 'N/A'}`);
  console.log(`Value: ${contract.contract_value || 'N/A'}`);
  console.log(`Text: ${contract.raw_text.substring(0, 100)}...`);
  console.log('-'.repeat(80));
});
```

## Notes

- The script is respectful of the website and includes delays between requests
- Duplicate contracts are automatically removed
- All timestamps are in ISO 8601 format
- The raw_text field always contains the complete original text for reference

## License

This is a utility script for educational and research purposes. Please respect the website's terms of service and robots.txt when using this scraper.
