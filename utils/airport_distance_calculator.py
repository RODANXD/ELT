from openai import AzureOpenAI
import json
import re
import pandas as pd
from config import API_KEY, AZURE_ENDPOINT, API_VERSION
from logger import setup_logger

logger = setup_logger("airport_distance")

client = AzureOpenAI(
    api_key=API_KEY,
    azure_endpoint=AZURE_ENDPOINT,
    api_version=API_VERSION
)

def calculate_airport_distance_with_ai(origin_code, destination_code):
    """
    Use AI to calculate the distance between two airports using their ISO codes.
    
    Args:
        origin_code (str): Origin airport ISO code (e.g., 'CDG')
        destination_code (str): Destination airport ISO code (e.g., 'HND')
    
    Returns:
        float: Distance in kilometers, or None if calculation fails
    """
    prompt = f"""
    Calculate the great circle distance between these two airports:
    
    Origin Airport: {origin_code}
    Destination Airport: {destination_code}
    
    Please provide:
    1. The full airport names for both codes
    2. The cities/countries they are located in
    3. The great circle distance between them in kilometers (rounded to nearest km)
    
    Return your response in this exact JSON format:
    {{
        "origin_airport": "airport name",
        "origin_location": "city, country",
        "destination_airport": "airport name", 
        "destination_location": "city, country",
        "distance_km": 9706
    }}
    
    Only return the JSON, no additional text.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a precise aviation distance calculator. Always return exact JSON format as requested."},
                {"role": "user", "content": prompt}
            ],
            temperature=0
        )
        
        raw_response = response.choices[0].message.content.strip()
        logger.info(f"AI response for {origin_code}-{destination_code}: {raw_response}")
        
        # Extract JSON from response
        json_text = _extract_json_from_response(raw_response)
        result = json.loads(json_text)
        
        distance = result.get('distance_km')
        if distance and isinstance(distance, (int, float)):
            logger.info(f"Distance calculated: {origin_code} to {destination_code} = {distance} km")
            return float(distance)
        else:
            logger.warning(f"Invalid distance returned for {origin_code}-{destination_code}")
            return None
            
    except Exception as e:
        logger.error(f"Error calculating distance for {origin_code}-{destination_code}: {e}")
        return None

def _extract_json_from_response(raw_text: str) -> str:
    """
    Extract JSON from AI response, handling various formats.
    """
    # Try to find JSON in code blocks first
    fenced_pattern = r"```(?:json)?\s*([^`]+)\s*```"
    match = re.search(fenced_pattern, raw_text, flags=re.IGNORECASE | re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Try to find JSON object directly
    json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
    match = re.search(json_pattern, raw_text, flags=re.DOTALL)
    if match:
        return match.group(0).strip()
    
    return raw_text.strip()

def process_air_travel_distances(source_file_path, origin_column='origin', destination_column='destination'):
    """
    Process an Excel file with air travel data and calculate distances for all routes.
    
    Args:
        source_file_path (str): Path to the Excel file with air travel data
        origin_column (str): Name of the origin airport column
        destination_column (str): Name of the destination airport column
    
    Returns:
        pd.DataFrame: DataFrame with added distance column
    """
    try:
        # Read the Excel file
        df = pd.read_excel(source_file_path)
        logger.info(f"Loaded {len(df)} records from {source_file_path}")
        
        # Create a distance column
        df['calculated_distance_km'] = None
        
        # Get unique route combinations to avoid duplicate calculations
        unique_routes = df[[origin_column, destination_column]].drop_duplicates()
        logger.info(f"Found {len(unique_routes)} unique routes to calculate")
        
        # Calculate distances for unique routes
        distance_cache = {}
        
        for _, route in unique_routes.iterrows():
            origin = route[origin_column]
            destination = route[destination_column]
            
            if pd.isna(origin) or pd.isna(destination):
                logger.warning(f"Skipping route with missing airport codes: {origin} -> {destination}")
                continue
                
            route_key = f"{origin}-{destination}"
            
            # Calculate distance using AI
            distance = calculate_airport_distance_with_ai(origin, destination)
            distance_cache[route_key] = distance
            
            logger.info(f"Calculated distance for {route_key}: {distance} km")
        
        # Apply distances to all matching rows
        for idx, row in df.iterrows():
            origin = row[origin_column]
            destination = row[destination_column]
            
            if pd.notna(origin) and pd.notna(destination):
                route_key = f"{origin}-{destination}"
                if route_key in distance_cache:
                    df.at[idx, 'calculated_distance_km'] = distance_cache[route_key]
        
        logger.info("Distance calculation completed")
        return df
        
    except Exception as e:
        logger.error(f"Error processing air travel distances: {e}")
        raise

def update_transformer_data_with_distances(source_file_path, transformer_file_path, 
                                         origin_column='origin', destination_column='destination'):
    """
    Update the transformer data Excel file with calculated distances.
    
    Args:
        source_file_path (str): Path to source air travel data
        transformer_file_path (str): Path to transformer data Excel file
        origin_column (str): Origin airport column name
        destination_column (str): Destination airport column name
    """
    try:
        # Process distances from source data
        df_with_distances = process_air_travel_distances(source_file_path, origin_column, destination_column)
        
        # Read the transformer data
        with pd.ExcelFile(transformer_file_path) as xls:
            # Read all sheets
            all_sheets = {}
            for sheet_name in xls.sheet_names:
                all_sheets[sheet_name] = pd.read_excel(xls, sheet_name=sheet_name)
        
        # Update FE1_EmissionActivityData sheet with distances
        if 'FE1_EmissionActivityData' in all_sheets:
            emission_df = all_sheets['FE1_EmissionActivityData']
            
            # If we have matching logic, update ConsumptionAmount with distances
            # This would need to be customized based on your specific matching logic
            logger.info("Updating FE1_EmissionActivityData with calculated distances")
            
            # For now, let's create a sample update - you'll need to customize this
            # based on how you want to match the source data to the emission data
            
        # Write back to Excel
        with pd.ExcelWriter(transformer_file_path, mode='w') as writer:
            for sheet_name, sheet_df in all_sheets.items():
                sheet_df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        logger.info(f"Updated transformer data saved to {transformer_file_path}")
        
        # Also save the processed source data with distances
        output_path = source_file_path.replace('.xlsx', '_with_distances.xlsx')
        df_with_distances.to_excel(output_path, index=False)
        logger.info(f"Source data with distances saved to {output_path}")
        
        return df_with_distances
        
    except Exception as e:
        logger.error(f"Error updating transformer data: {e}")
        raise

# Example usage function
def example_usage():
    """
    Example of how to use the airport distance calculator
    """
    # Calculate single distance
    distance = calculate_airport_distance_with_ai("CDG", "HND")
    print(f"CDG to HND distance: {distance} km")
    
    # Process entire file
    source_file = "files/Test Source Data_ AirTravel_dataset1.xlsx"
    transformer_file = "outputs/transformed_data.xlsx"
    
    df_with_distances = update_transformer_data_with_distances(
        source_file, transformer_file, 'origin', 'destination'
    )
    
    print(f"Processed {len(df_with_distances)} records with distances")

if __name__ == "__main__":
    example_usage()
