# Contract Awards Scraper

A Python script to scrape contract awards from https://www.war.gov/News/Contracts/ and output the data as JSON for use by other programs.

## Features

- Scrapes contract award information from DoD contract pages
- Handles date-based pagination
- Extracts structured information including:
  - Company names
  - Contract values
  - Locations
  - Contract numbers
  - Raw text content
- Outputs clean JSON format
- Built-in retry logic and error handling
- Configurable date ranges
- Removes duplicate entries

## Installation

1. Install Python 3.7 or higher

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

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
