"""
Example visualizations using the USA Spending Mapper.
Demonstrates different types of spending visualizations.
"""

from usaspending_mapper import USASpendingMapper
from datetime import datetime, timedelta
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd


def example_1_state_spending_heatmap():
    """
    Example 1: Create a state-level spending heat map for the past year.
    Shows total federal spending by state with color-coded intensity.
    """
    print("\n" + "="*60)
    print("EXAMPLE 1: State Spending Heat Map")
    print("="*60)

    mapper = USASpendingMapper()

    # Calculate date range (last 365 days)
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')

    # Fetch spending data
    data = mapper.fetch_spending_by_geography(
        geo_layer='state',
        start_date=start_date,
        end_date=end_date,
        scope='place_of_performance'
    )

    # Create choropleth map
    if data:
        mapper.create_choropleth_map(
            spending_data=data,
            output_file='outputs/example1_state_heatmap.png',
            title=f'Federal Spending by State ({start_date} to {end_date})',
            colormap='YlOrRd'
        )


def example_2_contract_vs_grants():
    """
    Example 2: Compare contract spending vs grant spending side-by-side.
    Creates two maps showing different spending categories.
    """
    print("\n" + "="*60)
    print("EXAMPLE 2: Contracts vs Grants Comparison")
    print("="*60)

    mapper = USASpendingMapper()

    # Fetch contract data
    contract_data = mapper.fetch_spending_by_geography(
        geo_layer='state',
        award_type_codes=['A', 'B', 'C', 'D'],  # Contract codes
        scope='place_of_performance'
    )

    # Fetch grant data
    grant_data = mapper.fetch_spending_by_geography(
        geo_layer='state',
        award_type_codes=['02', '03', '04', '05'],  # Grant codes
        scope='place_of_performance'
    )

    # Create comparison maps
    if contract_data:
        mapper.create_choropleth_map(
            spending_data=contract_data,
            output_file='outputs/example2_contracts.png',
            title='Federal Contract Spending by State',
            colormap='Blues'
        )

    if grant_data:
        mapper.create_choropleth_map(
            spending_data=grant_data,
            output_file='outputs/example2_grants.png',
            title='Federal Grant Spending by State',
            colormap='Greens'
        )


def example_3_defense_spending():
    """
    Example 3: Department of Defense spending only.
    Filter by specific agency.
    """
    print("\n" + "="*60)
    print("EXAMPLE 3: Department of Defense Spending")
    print("="*60)

    mapper = USASpendingMapper()

    # Note: Filtering by agency requires different API endpoint
    # This example shows the concept - you'd need to add agency filtering to the mapper
    data = mapper.fetch_spending_by_geography(
        geo_layer='state',
        award_type_codes=['A', 'B', 'C', 'D'],  # Contracts
        scope='place_of_performance'
    )

    if data:
        mapper.create_choropleth_map(
            spending_data=data,
            output_file='outputs/example3_defense_contracts.png',
            title='Defense Contract Spending by State',
            colormap='Reds'
        )


def example_4_multi_category_symbols():
    """
    Example 4: Create a symbol map showing different award types.
    Uses different markers for contracts, grants, loans, etc.
    """
    print("\n" + "="*60)
    print("EXAMPLE 4: Multi-Category Symbol Map")
    print("="*60)

    # This example demonstrates the concept
    # In production, you'd geocode actual award locations

    # Sample award data (would come from API with geocoding)
    sample_awards = [
        {'lat': 38.9072, 'lon': -77.0369, 'category': 'contracts', 'amount': 5000000},  # DC
        {'lat': 37.7749, 'lon': -122.4194, 'category': 'grants', 'amount': 2000000},  # SF
        {'lat': 41.8781, 'lon': -87.6298, 'category': 'loans', 'amount': 1000000},  # Chicago
        {'lat': 29.7604, 'lon': -95.3698, 'category': 'direct_payments', 'amount': 3000000},  # Houston
        {'lat': 33.4484, 'lon': -112.0740, 'category': 'other', 'amount': 500000},  # Phoenix
        # Add more sample data...
    ]

    mapper = USASpendingMapper()
    mapper.create_symbol_map(
        awards_data=sample_awards,
        output_file='outputs/example4_symbol_map.png',
        title='Federal Awards by Category (Sample Data)'
    )


def example_5_county_level_detail():
    """
    Example 5: County-level spending heat map.
    Shows spending at a more granular level.
    """
    print("\n" + "="*60)
    print("EXAMPLE 5: County-Level Spending Detail")
    print("="*60)

    mapper = USASpendingMapper()

    # Fetch county-level data
    data = mapper.fetch_spending_by_geography(
        geo_layer='county',
        start_date='2024-01-01',
        end_date='2024-12-31',
        scope='place_of_performance'
    )

    # Note: County-level visualization requires county shapefiles
    # This would create a very detailed map
    print("County-level data retrieved. Would need county shapefiles for visualization.")
    print(f"Total counties: {len(data.get('results', []))}")


def example_6_time_series_comparison():
    """
    Example 6: Compare spending across different time periods.
    Creates multiple maps to show temporal trends.
    """
    print("\n" + "="*60)
    print("EXAMPLE 6: Time Series Comparison")
    print("="*60)

    mapper = USASpendingMapper()

    # Define quarters
    quarters = [
        ('2024-Q1', '2024-01-01', '2024-03-31'),
        ('2024-Q2', '2024-04-01', '2024-06-30'),
        ('2024-Q3', '2024-07-01', '2024-09-30'),
        ('2024-Q4', '2024-10-01', '2024-12-31'),
    ]

    for quarter_name, start, end in quarters:
        data = mapper.fetch_spending_by_geography(
            geo_layer='state',
            start_date=start,
            end_date=end
        )

        if data:
            mapper.create_choropleth_map(
                spending_data=data,
                output_file=f'outputs/example6_spending_{quarter_name}.png',
                title=f'Federal Spending by State - {quarter_name}',
                colormap='viridis'
            )


def example_7_combined_visualization():
    """
    Example 7: Combined heat map with symbol overlays.
    Shows state-level spending heat map with individual award markers.
    """
    print("\n" + "="*60)
    print("EXAMPLE 7: Combined Heat Map + Award Symbols")
    print("="*60)

    mapper = USASpendingMapper()

    # Fetch state-level aggregate data
    spending_data = mapper.fetch_spending_by_geography(
        geo_layer='state',
        start_date='2024-01-01',
        end_date='2024-12-31'
    )

    # Sample individual awards (would need geocoding in production)
    sample_awards = [
        {'lat': 38.9072, 'lon': -77.0369, 'category': 'contracts', 'amount': 50000000},
        {'lat': 37.7749, 'lon': -122.4194, 'category': 'grants', 'amount': 20000000},
        {'lat': 33.7490, 'lon': -84.3880, 'category': 'contracts', 'amount': 15000000},
        {'lat': 42.3601, 'lon': -71.0589, 'category': 'grants', 'amount': 10000000},
        {'lat': 39.7392, 'lon': -104.9903, 'category': 'loans', 'amount': 8000000},
    ]

    if spending_data:
        mapper.create_combined_heatmap(
            spending_data=spending_data,
            awards_data=sample_awards,
            output_file='outputs/example7_combined_map.png',
            title='Federal Spending: State Heat Map with Major Awards'
        )


def example_8_custom_colormap():
    """
    Example 8: Custom color schemes for different visualizations.
    Demonstrates various matplotlib colormaps.
    """
    print("\n" + "="*60)
    print("EXAMPLE 8: Custom Color Schemes")
    print("="*60)

    mapper = USASpendingMapper()

    # Fetch data
    data = mapper.fetch_spending_by_geography(
        geo_layer='state',
        start_date='2024-01-01',
        end_date='2024-12-31'
    )

    # Create maps with different color schemes
    colormaps = [
        ('YlOrRd', 'Yellow-Orange-Red'),
        ('Blues', 'Blue Gradient'),
        ('RdPu', 'Red-Purple'),
        ('viridis', 'Viridis (perceptually uniform)'),
        ('plasma', 'Plasma'),
    ]

    for cmap, description in colormaps:
        if data:
            mapper.create_choropleth_map(
                spending_data=data,
                output_file=f'outputs/example8_{cmap}.png',
                title=f'Federal Spending - {description} Colormap',
                colormap=cmap
            )


def main():
    """Run all examples."""
    # Create outputs directory
    import os
    os.makedirs('outputs', exist_ok=True)

    print("\n" + "="*60)
    print("USA SPENDING GEOGRAPHIC VISUALIZATION EXAMPLES")
    print("="*60)

    # Run examples
    try:
        example_1_state_spending_heatmap()
    except Exception as e:
        print(f"Example 1 failed: {e}")

    try:
        example_2_contract_vs_grants()
    except Exception as e:
        print(f"Example 2 failed: {e}")

    try:
        example_3_defense_spending()
    except Exception as e:
        print(f"Example 3 failed: {e}")

    try:
        example_4_multi_category_symbols()
    except Exception as e:
        print(f"Example 4 failed: {e}")

    try:
        example_5_county_level_detail()
    except Exception as e:
        print(f"Example 5 failed: {e}")

    try:
        example_6_time_series_comparison()
    except Exception as e:
        print(f"Example 6 failed: {e}")

    try:
        example_7_combined_visualization()
    except Exception as e:
        print(f"Example 7 failed: {e}")

    try:
        example_8_custom_colormap()
    except Exception as e:
        print(f"Example 8 failed: {e}")

    print("\n" + "="*60)
    print("EXAMPLES COMPLETE")
    print("Check the 'outputs' directory for generated maps")
    print("="*60 + "\n")


if __name__ == '__main__':
    main()
