import time
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
from typing import Optional, Tuple
import re


class GeocodingService:
    def __init__(self, user_agent='company-network-viz'):
        self.geocoder = Nominatim(user_agent=user_agent)
        self.cache = {}

    def parse_location(self, raw_location: str) -> dict:
        """Parse a location string into components."""
        if not raw_location:
            return {}

        # Common patterns: "City, State" or "City, State, Country"
        parts = [p.strip() for p in raw_location.split(',')]

        result = {'raw': raw_location}

        if len(parts) >= 2:
            result['city'] = parts[0]
            result['state'] = parts[1]
            if len(parts) >= 3:
                result['country'] = parts[2]
            else:
                result['country'] = 'USA'
        else:
            # Single part - could be city or state
            result['location'] = parts[0] if parts else raw_location
            result['country'] = 'USA'

        return result

    def geocode(self, location: str, max_retries: int = 3) -> Optional[Tuple[float, float]]:
        """
        Convert a location string to latitude/longitude coordinates.

        Args:
            location: Location string (e.g., "Arlington, VA")
            max_retries: Maximum number of retry attempts

        Returns:
            Tuple of (latitude, longitude) or None if geocoding fails
        """
        if location in self.cache:
            return self.cache[location]

        for attempt in range(max_retries):
            try:
                # Add a delay to respect rate limits
                time.sleep(1)

                result = self.geocoder.geocode(location, timeout=10)

                if result:
                    coords = (result.latitude, result.longitude)
                    self.cache[location] = coords
                    return coords
                else:
                    # Try with country appended if not already there
                    if 'USA' not in location and 'United States' not in location:
                        return self.geocode(f"{location}, USA", max_retries=1)
                    return None

            except GeocoderTimedOut:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return None

            except GeocoderServiceError as e:
                print(f"Geocoding error for {location}: {e}")
                return None

        return None

    def geocode_parsed(self, parsed_location: dict) -> Optional[Tuple[float, float]]:
        """
        Geocode from parsed location components.

        Args:
            parsed_location: Dictionary with 'city', 'state', 'country' keys

        Returns:
            Tuple of (latitude, longitude) or None
        """
        if 'city' in parsed_location and 'state' in parsed_location:
            location_str = f"{parsed_location['city']}, {parsed_location['state']}"
            if 'country' in parsed_location:
                location_str += f", {parsed_location['country']}"
        elif 'location' in parsed_location:
            location_str = parsed_location['location']
        else:
            location_str = parsed_location.get('raw', '')

        return self.geocode(location_str)

    def batch_geocode(self, locations: list, delay: float = 1.0) -> dict:
        """
        Geocode multiple locations with rate limiting.

        Args:
            locations: List of location strings
            delay: Delay between requests in seconds

        Returns:
            Dictionary mapping locations to coordinates
        """
        results = {}

        for location in locations:
            if location:
                coords = self.geocode(location)
                results[location] = coords
                time.sleep(delay)

        return results
