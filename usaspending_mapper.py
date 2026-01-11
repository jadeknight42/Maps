"""
USA Spending Geographic Visualizer using GeoPandas
Visualizes federal spending data on US maps with:
- Heat maps by spending amount
- Different symbols for spending categories
- Proper Alaska/Hawaii positioning
"""

import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
import requests
from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np


class USASpendingMapper:
    """
    Fetches data from USA Spending API and visualizes it on US maps using GeoPandas.
    """

    API_BASE_URL = "https://api.usaspending.gov/api/v2"

    # Award type categories with symbols and colors
    AWARD_CATEGORIES = {
        'contracts': {
            'codes': ['A', 'B', 'C', 'D'],  # BPA, Purchase Order, Delivery Order, Definitive Contract
            'color': '#1f77b4',  # Blue
            'marker': 's',  # Square
            'label': 'Contracts'
        },
        'grants': {
            'codes': ['02', '03', '04', '05'],  # Block Grant, Formula Grant, Project Grant, Cooperative Agreement
            'color': '#2ca02c',  # Green
            'marker': 'o',  # Circle
            'label': 'Grants'
        },
        'loans': {
            'codes': ['07', '08'],  # Direct Loan, Guaranteed Loan
            'color': '#9467bd',  # Purple
            'marker': '^',  # Triangle
            'label': 'Loans'
        },
        'direct_payments': {
            'codes': ['06', '10'],  # Direct Payment, Direct Payment with Unrestricted Use
            'color': '#ff7f0e',  # Orange
            'marker': 'D',  # Diamond
            'label': 'Direct Payments'
        },
        'other': {
            'codes': ['09', '11'],  # Insurance, Other
            'color': '#bcbd22',  # Yellow-green
            'marker': 'v',  # Triangle down
            'label': 'Other Assistance'
        }
    }

    def __init__(self, cache_dir: str = "cache"):
        """Initialize the mapper with optional cache directory."""
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)

    def fetch_spending_by_geography(
        self,
        geo_layer: str = 'state',
        start_date: str = None,
        end_date: str = None,
        award_type_codes: List[str] = None,
        scope: str = 'place_of_performance'
    ) -> Dict:
        """
        Fetch spending data from USA Spending API.

        Args:
            geo_layer: 'state', 'county', or 'district'
            start_date: Format 'YYYY-MM-DD' (defaults to 1 year ago)
            end_date: Format 'YYYY-MM-DD' (defaults to today)
            award_type_codes: List of award type codes (defaults to all)
            scope: 'place_of_performance' or 'recipient_location'

        Returns:
            Dict with API response data
        """
        # Set default dates
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')

        endpoint = f"{self.API_BASE_URL}/search/spending_by_geography/"

        payload = {
            "scope": scope,
            "geo_layer": geo_layer,
            "filters": {
                "time_period": [{"start_date": start_date, "end_date": end_date}]
            }
        }

        # Add award type filter if specified
        if award_type_codes:
            payload["filters"]["award_type_codes"] = award_type_codes

        print(f"Fetching {geo_layer} spending data from {start_date} to {end_date}...")

        try:
            response = requests.post(endpoint, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()

            # Cache the response
            cache_file = self.cache_dir / f"spending_{geo_layer}_{start_date}_{end_date}.json"
            with open(cache_file, 'w') as f:
                json.dump(data, f, indent=2)

            print(f"Retrieved {len(data.get('results', []))} records")
            return data

        except requests.exceptions.RequestException as e:
            print(f"Error fetching data: {e}")
            return {}

    def transform_alaska_hawaii(self, states_gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        """
        Transform Alaska and Hawaii geometries for better visualization.
        Places them below the continental US.

        Args:
            states_gdf: GeoDataFrame with US states

        Returns:
            Transformed GeoDataFrame
        """
        # Separate states
        alaska = states_gdf[states_gdf['STUSPS'] == 'AK'].copy()
        hawaii = states_gdf[states_gdf['STUSPS'] == 'HI'].copy()
        mainland = states_gdf[~states_gdf['STUSPS'].isin(['AK', 'HI'])].copy()

        if len(alaska) > 0:
            # Transform Alaska: scale down 50%, rotate 32°, translate
            center_ak = alaska.geometry.centroid.iloc[0]
            alaska['geometry'] = alaska.geometry.translate(xoff=1300000, yoff=-4900000)
            alaska['geometry'] = alaska.geometry.scale(xfact=0.5, yfact=0.5, origin=center_ak)
            alaska['geometry'] = alaska.geometry.rotate(32, origin=center_ak)

        if len(hawaii) > 0:
            # Transform Hawaii: rotate 24°, translate
            center_hi = hawaii.geometry.centroid.iloc[0]
            hawaii['geometry'] = hawaii.geometry.translate(xoff=5400000, yoff=-1500000)
            hawaii['geometry'] = hawaii.geometry.rotate(24, origin=center_hi)

        # Concatenate back together
        return pd.concat([mainland, alaska, hawaii], ignore_index=True)

    def create_choropleth_map(
        self,
        spending_data: Dict,
        shapefile_path: str = None,
        output_file: str = 'spending_map.png',
        title: str = 'Federal Spending by State',
        colormap: str = 'YlOrRd'
    ) -> None:
        """
        Create a choropleth map colored by spending amount.

        Args:
            spending_data: Response from USA Spending API
            shapefile_path: Path to US states shapefile (optional, will download if None)
            output_file: Output filename for the map
            title: Map title
            colormap: Matplotlib colormap name
        """
        # Load or download US states shapefile
        if shapefile_path:
            states = gpd.read_file(shapefile_path)
        else:
            # Use Natural Earth data (built-in to geopandas)
            states = gpd.read_file(gpd.datasets.get_path('naturalearth_lowres'))
            states = states[states['name'] == 'United States of America']
            # Note: For production, download proper US states shapefile from Census Bureau

        # Convert API data to DataFrame
        results = spending_data.get('results', [])
        if not results:
            print("No data to visualize")
            return

        df = pd.DataFrame(results)

        # Merge spending data with geography
        states = states.merge(df, left_on='STUSPS', right_on='shape_code', how='left')

        # Fill NaN values with 0 for states with no spending
        states['aggregated_amount'] = states.get('aggregated_amount', 0).fillna(0)

        # Transform Alaska and Hawaii
        states = self.transform_alaska_hawaii(states)

        # Create figure
        fig, ax = plt.subplots(1, 1, figsize=(20, 12))

        # Plot choropleth
        states.plot(
            column='aggregated_amount',
            cmap=colormap,
            scheme='quantiles',
            k=7,  # Number of color classes
            legend=True,
            legend_kwds={
                'label': "Spending Amount ($)",
                'orientation': "horizontal",
                'shrink': 0.5
            },
            edgecolor='black',
            linewidth=0.5,
            ax=ax
        )

        ax.set_title(title, fontsize=20, fontweight='bold')
        ax.axis('off')

        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Choropleth map saved to {output_file}")
        plt.close()

    def create_symbol_map(
        self,
        awards_data: List[Dict],
        shapefile_path: str = None,
        output_file: str = 'awards_symbol_map.png',
        title: str = 'Federal Awards by Type'
    ) -> None:
        """
        Create a map with different symbols for different award categories.

        Args:
            awards_data: List of award dictionaries with lat, lon, type, amount
            shapefile_path: Path to US states shapefile
            output_file: Output filename
            title: Map title
        """
        # Load US states
        if shapefile_path:
            states = gpd.read_file(shapefile_path)
        else:
            states = gpd.read_file(gpd.datasets.get_path('naturalearth_lowres'))
            states = states[states['name'] == 'United States of America']

        # Transform Alaska and Hawaii
        states = self.transform_alaska_hawaii(states)

        # Create figure
        fig, ax = plt.subplots(1, 1, figsize=(20, 12))

        # Plot base map
        states.boundary.plot(ax=ax, edgecolor='black', linewidth=0.5)

        # Plot awards by category
        for category, config in self.AWARD_CATEGORIES.items():
            category_awards = [a for a in awards_data if a.get('category') == category]

            if category_awards:
                # Convert to GeoDataFrame
                gdf = gpd.GeoDataFrame(
                    category_awards,
                    geometry=gpd.points_from_xy(
                        [a['lon'] for a in category_awards],
                        [a['lat'] for a in category_awards]
                    )
                )

                # Plot points
                gdf.plot(
                    ax=ax,
                    marker=config['marker'],
                    color=config['color'],
                    markersize=50,
                    alpha=0.6,
                    label=config['label']
                )

        ax.set_title(title, fontsize=20, fontweight='bold')
        ax.legend(loc='lower left', fontsize=12)
        ax.axis('off')

        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Symbol map saved to {output_file}")
        plt.close()

    def create_combined_heatmap(
        self,
        spending_data: Dict,
        awards_data: List[Dict] = None,
        shapefile_path: str = None,
        output_file: str = 'combined_spending_map.png',
        title: str = 'Federal Spending Heat Map with Award Locations'
    ) -> None:
        """
        Create a combined map with choropleth heat map and award markers.

        Args:
            spending_data: State-level spending data from API
            awards_data: Individual award locations (optional)
            shapefile_path: Path to shapefile
            output_file: Output filename
            title: Map title
        """
        # Load states
        if shapefile_path:
            states = gpd.read_file(shapefile_path)
        else:
            states = gpd.read_file(gpd.datasets.get_path('naturalearth_lowres'))
            states = states[states['name'] == 'United States of America']

        # Merge spending data
        results = spending_data.get('results', [])
        df = pd.DataFrame(results)
        states = states.merge(df, left_on='STUSPS', right_on='shape_code', how='left')
        states['aggregated_amount'] = states.get('aggregated_amount', 0).fillna(0)

        # Transform Alaska and Hawaii
        states = self.transform_alaska_hawaii(states)

        # Create figure
        fig, ax = plt.subplots(1, 1, figsize=(24, 14))

        # Plot choropleth base layer
        states.plot(
            column='aggregated_amount',
            cmap='YlOrRd',
            scheme='quantiles',
            k=7,
            legend=True,
            legend_kwds={
                'label': "Total Spending ($)",
                'orientation': "horizontal",
                'shrink': 0.4,
                'pad': 0.05
            },
            edgecolor='black',
            linewidth=0.5,
            alpha=0.7,
            ax=ax
        )

        # Overlay award markers if provided
        if awards_data:
            for category, config in self.AWARD_CATEGORIES.items():
                category_awards = [a for a in awards_data if a.get('category') == category]

                if category_awards:
                    gdf = gpd.GeoDataFrame(
                        category_awards,
                        geometry=gpd.points_from_xy(
                            [a['lon'] for a in category_awards],
                            [a['lat'] for a in category_awards]
                        )
                    )

                    # Scale marker size by award amount
                    sizes = [np.log10(a.get('amount', 1000) + 1) * 10 for a in category_awards]

                    gdf.plot(
                        ax=ax,
                        marker=config['marker'],
                        color=config['color'],
                        markersize=sizes,
                        alpha=0.8,
                        label=config['label'],
                        edgecolors='white',
                        linewidth=0.5
                    )

            # Add legend for markers
            ax.legend(loc='lower left', fontsize=10, framealpha=0.9)

        ax.set_title(title, fontsize=22, fontweight='bold', pad=20)
        ax.axis('off')

        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Combined heat map saved to {output_file}")
        plt.close()

    def create_interactive_map(
        self,
        spending_data: Dict,
        output_file: str = 'interactive_spending_map.html'
    ) -> None:
        """
        Create an interactive HTML map using Folium.

        Args:
            spending_data: USA Spending API data
            output_file: Output HTML filename
        """
        try:
            import folium
            from folium.plugins import HeatMap
        except ImportError:
            print("Install folium for interactive maps: pip install folium")
            return

        # Create base map centered on USA
        m = folium.Map(location=[39.8283, -98.5795], zoom_start=4)

        # Convert spending data to heat map points
        results = spending_data.get('results', [])
        heat_data = []

        for result in results:
            # Note: Would need to geocode state codes to lat/lon
            # This is a placeholder - implement geocoding
            pass

        # Add heat map layer
        if heat_data:
            HeatMap(heat_data).add_to(m)

        m.save(output_file)
        print(f"Interactive map saved to {output_file}")


def main():
    """Example usage of USASpendingMapper."""
    mapper = USASpendingMapper()

    # Example 1: Fetch and visualize state-level spending (last year)
    print("\n=== Fetching State-Level Spending Data ===")
    spending_data = mapper.fetch_spending_by_geography(
        geo_layer='state',
        start_date='2024-01-01',
        end_date='2024-12-31'
    )

    # Create choropleth map
    if spending_data:
        mapper.create_choropleth_map(
            spending_data,
            output_file='state_spending_heatmap.png',
            title='Federal Spending by State (2024)'
        )

    # Example 2: Fetch contracts only
    print("\n=== Fetching Contract Awards Only ===")
    contract_data = mapper.fetch_spending_by_geography(
        geo_layer='state',
        start_date='2024-01-01',
        end_date='2024-12-31',
        award_type_codes=['A', 'B', 'C', 'D']  # Contracts only
    )

    if contract_data:
        mapper.create_choropleth_map(
            contract_data,
            output_file='contract_spending_map.png',
            title='Federal Contract Spending by State (2024)',
            colormap='Blues'
        )

    # Example 3: County-level data
    print("\n=== Fetching County-Level Data ===")
    county_data = mapper.fetch_spending_by_geography(
        geo_layer='county',
        start_date='2024-01-01',
        end_date='2024-12-31'
    )

    print("\n=== Maps Generated Successfully ===")


if __name__ == '__main__':
    main()
