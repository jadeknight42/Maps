"""
Geocoding helper for converting addresses and locations to coordinates.
Supports multiple geocoding services.
"""

import requests
from typing import Dict, Optional, Tuple
import time
from pathlib import Path
import json


class Geocoder:
    """
    Handles geocoding of addresses and locations to lat/lon coordinates.
    Includes caching to avoid repeated API calls.
    """

    # State name to abbreviation mapping
    STATE_ABBREV = {
        'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR',
        'California': 'CA', 'Colorado': 'CO', 'Connecticut': 'CT', 'Delaware': 'DE',
        'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI', 'Idaho': 'ID',
        'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA', 'Kansas': 'KS',
        'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME', 'Maryland': 'MD',
        'Massachusetts': 'MA', 'Michigan': 'MI', 'Minnesota': 'MN', 'Mississippi': 'MS',
        'Missouri': 'MO', 'Montana': 'MT', 'Nebraska': 'NE', 'Nevada': 'NV',
        'New Hampshire': 'NH', 'New Jersey': 'NJ', 'New Mexico': 'NM', 'New York': 'NY',
        'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH', 'Oklahoma': 'OK',
        'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC',
        'South Dakota': 'SD', 'Tennessee': 'TN', 'Texas': 'TX', 'Utah': 'UT',
        'Vermont': 'VT', 'Virginia': 'VA', 'Washington': 'WA', 'West Virginia': 'WV',
        'Wisconsin': 'WI', 'Wyoming': 'WY', 'District of Columbia': 'DC',
        'Puerto Rico': 'PR', 'Guam': 'GU', 'Virgin Islands': 'VI'
    }

    # State center coordinates (approximate)
    STATE_CENTERS = {
        'AL': (32.806671, -86.791130), 'AK': (61.370716, -152.404419),
        'AZ': (33.729759, -111.431221), 'AR': (34.969704, -92.373123),
        'CA': (36.116203, -119.681564), 'CO': (39.059811, -105.311104),
        'CT': (41.597782, -72.755371), 'DE': (39.318523, -75.507141),
        'FL': (27.766279, -81.686783), 'GA': (33.040619, -83.643074),
        'HI': (21.094318, -157.498337), 'ID': (44.240459, -114.478828),
        'IL': (40.349457, -88.986137), 'IN': (39.849426, -86.258278),
        'IA': (42.011539, -93.210526), 'KS': (38.526600, -96.726486),
        'KY': (37.668140, -84.670067), 'LA': (31.169546, -91.867805),
        'ME': (44.693947, -69.381927), 'MD': (39.063946, -76.802101),
        'MA': (42.230171, -71.530106), 'MI': (43.326618, -84.536095),
        'MN': (45.694454, -93.900192), 'MS': (32.741646, -89.678696),
        'MO': (38.456085, -92.288368), 'MT': (46.921925, -110.454353),
        'NE': (41.125370, -98.268082), 'NV': (38.313515, -117.055374),
        'NH': (43.452492, -71.563896), 'NJ': (40.298904, -74.521011),
        'NM': (34.840515, -106.248482), 'NY': (42.165726, -74.948051),
        'NC': (35.630066, -79.806419), 'ND': (47.528912, -99.784012),
        'OH': (40.388783, -82.764915), 'OK': (35.565342, -96.928917),
        'OR': (44.572021, -122.070938), 'PA': (40.590752, -77.209755),
        'RI': (41.680893, -71.511780), 'SC': (33.856892, -80.945007),
        'SD': (44.299782, -99.438828), 'TN': (35.747845, -86.692345),
        'TX': (31.054487, -97.563461), 'UT': (40.150032, -111.862434),
        'VT': (44.045876, -72.710686), 'VA': (37.769337, -78.169968),
        'WA': (47.400902, -121.490494), 'WV': (38.491226, -80.954453),
        'WI': (44.268543, -89.616508), 'WY': (42.755966, -107.302490),
        'DC': (38.897438, -77.026817), 'PR': (18.220833, -66.590149)
    }

    def __init__(self, cache_file: str = "geocode_cache.json"):
        """Initialize geocoder with cache."""
        self.cache_file = Path(cache_file)
        self.cache = self._load_cache()

    def _load_cache(self) -> Dict:
        """Load geocoding cache from file."""
        if self.cache_file.exists():
            with open(self.cache_file, 'r') as f:
                return json.load(f)
        return {}

    def _save_cache(self):
        """Save geocoding cache to file."""
        with open(self.cache_file, 'w') as f:
            json.dump(self.cache, f, indent=2)

    def geocode_nominatim(self, address: str) -> Optional[Tuple[float, float]]:
        """
        Geocode using OpenStreetMap Nominatim (free, no API key).

        Args:
            address: Address string

        Returns:
            (lat, lon) tuple or None if not found
        """
        # Check cache
        if address in self.cache:
            cached = self.cache[address]
            if cached:
                return (cached['lat'], cached['lon'])
            return None

        # Nominatim requires User-Agent
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            'q': address,
            'format': 'json',
            'limit': 1
        }
        headers = {
            'User-Agent': 'USASpendingMapper/1.0'
        }

        try:
            # Be respectful - rate limit to 1 request per second
            time.sleep(1)

            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()

            data = response.json()
            if data:
                lat = float(data[0]['lat'])
                lon = float(data[0]['lon'])

                # Cache result
                self.cache[address] = {'lat': lat, 'lon': lon}
                self._save_cache()

                return (lat, lon)

        except Exception as e:
            print(f"Geocoding error for '{address}': {e}")

        # Cache negative result
        self.cache[address] = None
        self._save_cache()
        return None

    def geocode_state(self, state: str) -> Optional[Tuple[float, float]]:
        """
        Get center coordinates for a US state.

        Args:
            state: State name or abbreviation

        Returns:
            (lat, lon) tuple
        """
        # Convert full name to abbreviation
        if len(state) > 2:
            state = self.STATE_ABBREV.get(state, state)

        # Look up coordinates
        return self.STATE_CENTERS.get(state.upper())

    def geocode_city_state(self, city: str, state: str) -> Optional[Tuple[float, float]]:
        """
        Geocode a city, state combination.

        Args:
            city: City name
            state: State name or abbreviation

        Returns:
            (lat, lon) tuple or None
        """
        # Construct address
        if len(state) > 2:
            state = self.STATE_ABBREV.get(state, state)

        address = f"{city}, {state}, USA"
        return self.geocode_nominatim(address)

    def parse_and_geocode(self, location_string: str) -> Optional[Tuple[float, float]]:
        """
        Parse a location string and geocode it.
        Handles various formats:
        - "City, State"
        - "City, ST"
        - "State"
        - "ST"

        Args:
            location_string: Location string from contract data

        Returns:
            (lat, lon) tuple or None
        """
        if not location_string:
            return None

        # Clean the string
        location = location_string.strip()

        # Check if it's just a state
        if location.upper() in self.STATE_CENTERS:
            return self.STATE_CENTERS[location.upper()]

        # Check if it's a full state name
        if location in self.STATE_ABBREV:
            abbrev = self.STATE_ABBREV[location]
            return self.STATE_CENTERS.get(abbrev)

        # Try to parse "City, State" format
        if ',' in location:
            parts = [p.strip() for p in location.split(',')]
            if len(parts) >= 2:
                city = parts[0]
                state = parts[1]
                return self.geocode_city_state(city, state)

        # Fall back to Nominatim for full address
        return self.geocode_nominatim(location)

    def batch_geocode(
        self,
        locations: list,
        delay: float = 1.0
    ) -> Dict[str, Optional[Tuple[float, float]]]:
        """
        Geocode multiple locations.

        Args:
            locations: List of location strings
            delay: Delay between requests in seconds

        Returns:
            Dict mapping location strings to (lat, lon) tuples
        """
        results = {}

        for i, location in enumerate(locations):
            print(f"Geocoding {i+1}/{len(locations)}: {location}")

            coords = self.parse_and_geocode(location)
            results[location] = coords

            # Rate limiting
            if i < len(locations) - 1:
                time.sleep(delay)

        return results


def main():
    """Example usage of geocoder."""
    geocoder = Geocoder()

    # Example 1: Geocode state
    print("\nExample 1: State geocoding")
    coords = geocoder.geocode_state("California")
    print(f"California center: {coords}")

    # Example 2: Geocode city, state
    print("\nExample 2: City, State geocoding")
    coords = geocoder.geocode_city_state("San Francisco", "CA")
    print(f"San Francisco, CA: {coords}")

    # Example 3: Parse various formats
    print("\nExample 3: Parse and geocode various formats")
    test_locations = [
        "CA",
        "Texas",
        "Seattle, WA",
        "Boston, Massachusetts",
    ]

    for loc in test_locations:
        coords = geocoder.parse_and_geocode(loc)
        print(f"{loc}: {coords}")

    # Example 4: Batch geocoding
    print("\nExample 4: Batch geocoding")
    locations = [
        "New York, NY",
        "Los Angeles, CA",
        "Chicago, IL",
        "Houston, TX",
        "Phoenix, AZ"
    ]

    results = geocoder.batch_geocode(locations)
    for loc, coords in results.items():
        print(f"{loc}: {coords}")


if __name__ == '__main__':
    main()
