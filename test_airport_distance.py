#!/usr/bin/env python3
"""
Test script to demonstrate AI-powered airport distance calculation for air travel data
"""

import pandas as pd
import os
from utils.airport_distance_calculator import (
    calculate_airport_distance_with_ai,
    process_air_travel_distances,
    update_transformer_data_with_distances
)
from logger import setup_logger

logger = setup_logger("test_airport_distance")

def test_single_airport_distance():
    """Test calculating distance between two specific airports"""
    print("=== Testing Single Airport Distance Calculation ===")
    
    # Test the example from the requirement: CDG to HND
    origin = "CDG"
    destination = "HND" 
    
    print(f"Calculating distance from {origin} to {destination}...")
    
    try:
        distance = calculate_airport_distance_with_ai(origin, destination)
        print(f"✅ Distance calculated: {distance} km")
        
        # Check if it's close to the expected 9706 km
        expected = 9706
        if distance and abs(distance - expected) < 500:  # Allow 500km tolerance
            print(f"✅ Distance is within expected range (expected ~{expected} km)")
        else:
            print(f"⚠️  Distance differs from expected {expected} km")
            
    except Exception as e:
        print(f"❌ Error calculating distance: {e}")

def test_multiple_airport_pairs():
    """Test calculating distances for multiple airport pairs"""
    print("\n=== Testing Multiple Airport Pairs ===")
    
    test_pairs = [
        ("JFK", "LHR"),  # New York to London
        ("LAX", "NRT"),  # Los Angeles to Tokyo
        ("DXB", "SIN"),  # Dubai to Singapore
        ("FRA", "SYD"),  # Frankfurt to Sydney
    ]
    
    for origin, destination in test_pairs:
        print(f"\nCalculating {origin} → {destination}...")
        try:
            distance = calculate_airport_distance_with_ai(origin, destination)
            print(f"✅ {origin} to {destination}: {distance} km")
        except Exception as e:
            print(f"❌ Error for {origin}-{destination}: {e}")

def create_sample_air_travel_data():
    """Create sample air travel data for testing"""
    print("\n=== Creating Sample Air Travel Data ===")
    
    sample_data = {
        'origin': ['CDG', 'JFK', 'LAX', 'DXB', 'FRA'],
        'destination': ['HND', 'LHR', 'NRT', 'SIN', 'SYD'],
        'ticket_price': [1200, 800, 1500, 900, 1800],
        'passenger_count': [1, 2, 1, 1, 3],
        'travel_date': ['2024-01-15', '2024-02-20', '2024-03-10', '2024-04-05', '2024-05-12']
    }
    
    df = pd.DataFrame(sample_data)
    sample_file = 'files/sample_air_travel_data.xlsx'
    
    # Create files directory if it doesn't exist
    os.makedirs('files', exist_ok=True)
    
    df.to_excel(sample_file, index=False)
    print(f"✅ Sample data created: {sample_file}")
    print(df.to_string(index=False))
    
    return sample_file

def test_process_air_travel_file():
    """Test processing an entire Excel file with air travel data"""
    print("\n=== Testing Air Travel File Processing ===")
    
    # Create sample data first
    sample_file = create_sample_air_travel_data()
    
    try:
        # Process the file to calculate distances
        df_with_distances = process_air_travel_distances(sample_file, 'origin', 'destination')
        
        print("\n✅ Processing completed! Results:")
        print(df_with_distances[['origin', 'destination', 'calculated_distance_km']].to_string(index=False))
        
        # Save results
        output_file = sample_file.replace('.xlsx', '_with_distances.xlsx')
        df_with_distances.to_excel(output_file, index=False)
        print(f"\n✅ Results saved to: {output_file}")
        
        return df_with_distances
        
    except Exception as e:
        print(f"❌ Error processing file: {e}")
        return None

def test_with_real_data():
    """Test with the actual air travel dataset if it exists"""
    print("\n=== Testing with Real Air Travel Data ===")
    
    real_file = "files/Test Source Data_ AirTravel_dataset1.xlsx"
    
    if os.path.exists(real_file):
        print(f"Found real data file: {real_file}")
        
        try:
            # First, let's examine the file structure
            df = pd.read_excel(real_file)
            print(f"✅ File loaded successfully. Shape: {df.shape}")
            print("Columns:", list(df.columns))
            print("\nFirst few rows:")
            print(df.head().to_string())
            
            # Look for origin/destination columns
            origin_col = None
            dest_col = None
            
            for col in df.columns:
                col_lower = col.lower()
                if 'origin' in col_lower or 'departure' in col_lower or 'from' in col_lower:
                    origin_col = col
                elif 'destination' in col_lower or 'arrival' in col_lower or 'to' in col_lower:
                    dest_col = col
            
            if origin_col and dest_col:
                print(f"\n✅ Found columns - Origin: '{origin_col}', Destination: '{dest_col}'")
                
                # Process a small sample (first 3 rows) to test
                sample_df = df.head(3)
                print(f"\nProcessing sample data (first 3 rows)...")
                
                for idx, row in sample_df.iterrows():
                    origin = row[origin_col]
                    destination = row[dest_col]
                    print(f"Row {idx}: {origin} → {destination}")
                    
                    try:
                        distance = calculate_airport_distance_with_ai(str(origin), str(destination))
                        print(f"  ✅ Distance: {distance} km")
                    except Exception as e:
                        print(f"  ❌ Error: {e}")
                        
            else:
                print("❌ Could not find origin/destination columns")
                print("Available columns:", list(df.columns))
                
        except Exception as e:
            print(f"❌ Error reading real data: {e}")
    else:
        print(f"Real data file not found: {real_file}")

def main():
    """Run all tests"""
    print("🚀 Starting Airport Distance Calculation Tests")
    print("=" * 60)
    
    # Test 1: Single airport distance
    test_single_airport_distance()
    
    # Test 2: Multiple airport pairs
    test_multiple_airport_pairs()
    
    # Test 3: Process sample Excel file
    test_process_air_travel_file()
    
    # Test 4: Try with real data if available
    test_with_real_data()
    
    print("\n" + "=" * 60)
    print("🎉 Testing completed!")
    print("\nTo integrate this feature:")
    print("1. Ensure your GPT mapping includes 'consumption_type': 'Distance' for ConsumptionAmount")
    print("2. Make sure origin and destination columns are properly mapped")
    print("3. The transformer will automatically calculate distances using AI")

if __name__ == "__main__":
    main()
