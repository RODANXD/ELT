import pandas as pd

def ensure_audit_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure created_at & updated_at exist and are string (varchar)."""
    for col in ('created_at', 'updated_at'):
        if col not in df.columns:
            df[col] = None
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime('%Y-%m-%d %H:%M:%S')
        df[col] = df[col].fillna('')
    return df

def get_next_incremental_id(df: pd.DataFrame, column_name: str):
    """Get next incremental ID for auto-increment columns"""
    if df.empty:
        return 1
    
    if column_name in df.columns:
        max_id = df[column_name].max()
        return max_id + 1 if pd.notna(max_id) else 1
    return None

def transform_dimension(source_value: str, dest_df: pd.DataFrame,
                        value_column: str, id_column: str) -> pd.DataFrame:
    # Create a fresh DataFrame with only the user's data
    now = pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
    new_record = pd.DataFrame({
        id_column: [1],  # Start with ID 1 for user data
        value_column: [source_value],
        'created_at': [now],
        'updated_at': [now]
    })
    
    # Ensure all columns from dest_df are present
    for col in dest_df.columns:
        if col not in new_record.columns:
            new_record[col] = None
    
    # Reorder columns to match destination schema
    new_record = new_record[dest_df.columns]
    return new_record


def transform_D_Date(mapping, source_df, ReportingYear) -> pd.DataFrame:
    

    if mapping['DateKey']['source_column'] is not None and mapping['DateKey']['source_column'] in source_df.columns:
        
        # Get the date column
        date_col = source_df[mapping['DateKey']['source_column']]
        
        # Calculate quarter start dates (first day of the quarter)
        quarter_start = date_col.dt.to_period('Q').dt.start_time
        
        # Calculate quarter end dates (last day of the quarter)
        quarter_end = date_col.dt.to_period('Q').dt.end_time
        
        date_df = pd.DataFrame({
            'DateKey': date_col.dt.strftime('%Y%m%d'),
            'StartDate': quarter_start.dt.strftime('%d-%m-%Y'),
            'EndDate': quarter_end.dt.strftime('%d-%m-%Y'),
            'Description': date_col.dt.year.astype(str) + ' Quarter ' + date_col.dt.quarter.astype(str) + ' Report',
            'Year': date_col.dt.year,
            'Quarter': date_col.dt.quarter,
            'Month': date_col.dt.month,
            'Day': date_col.dt.day,
            'created_at': pd.Timestamp.now(),
            'updated_at': pd.Timestamp.now()
        })
   
    else:
        
        date_df = pd.DataFrame({
            'DateKey': [f"{ReportingYear}0101"],
            'StartDate': [f"01-01-{ReportingYear}"],
            'EndDate': [f"31-12-{ReportingYear}"],
            'Description': [f"{ReportingYear} Annual Report"],
            'Year': [ReportingYear],
            'Quarter': [1],
            'Month': [1],
            'Day': [1],
            'created_at': [pd.Timestamp.now()],
            'updated_at': [pd.Timestamp.now()]
        })


    date_df = date_df.astype({
    'DateKey': 'int64',
    'Year': 'int64',
    'Quarter': 'int64',
    'Month': 'int64',
    'Day': 'int64'
})
    date_df['StartDate'] = pd.to_datetime(date_df['StartDate'], errors='coerce')
    date_df['EndDate']   = pd.to_datetime(date_df['EndDate'],   errors='coerce')
    date_df = ensure_audit_columns(date_df)

    # Ensure DateKey is unique
    date_df = date_df.drop_duplicates(subset='DateKey').reset_index(drop=True)

    return date_df

def relate_country_company(country: str, company: str,
                           company_df: pd.DataFrame,
                           country_df: pd.DataFrame) -> pd.DataFrame:
    """
    Establish relationship between company and country
    and ensure CountryID is int + audit columns are varchar.
    """
    # 1. Link company to country - since both are fresh DataFrames with single records, use ID 1
    if not country_df.empty and not company_df.empty:
        country_id = 1  # Fresh country table starts with ID 1
        company_df.loc[company_df['CompanyName'] == company, 'CountryID'] = country_id

    # 2. Enforce correct dtypes + audit columns
    company_df = ensure_audit_columns(company_df)
    if 'Industry' in company_df.columns:
        company_df['Industry'] = company_df['Industry'].fillna('')
    company_df = company_df.astype({'CountryID': 'Int64'})

    return company_df

def transform_D_Currency(mapping: pd.DataFrame, source_df: pd.DataFrame, dest_df: pd.DataFrame) -> pd.DataFrame:
    # Create a fresh DataFrame with only user's currency data
    result_records = []
    
    if mapping['CurrencyID']['source_column'] is not None and mapping['CurrencyID']['source_column'] in source_df.columns:
        # Get unique currencies from source_df
        unique_currencies = source_df[mapping['CurrencyID']['source_column']].dropna().unique()
        
        # Create new records for each unique currency
        for idx, currency in enumerate(unique_currencies, 1):
            new_record = {
                'CurrencyID': idx,
                'CurrencyCode': currency,
                'CurrencyName': currency,
                'created_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S'),
                'updated_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            result_records.append(new_record)
    
    # Create fresh DataFrame with user data only
    if result_records:
        result_df = pd.DataFrame(result_records)
        # Ensure all columns from dest_df are present
        for col in dest_df.columns:
            if col not in result_df.columns:
                result_df[col] = None
        # Reorder columns to match destination schema
        result_df = result_df[dest_df.columns]
        return result_df
    else:
        # Return empty DataFrame with correct schema if no currencies found
        return pd.DataFrame(columns=dest_df.columns)

def transform_emission_source_provider(mapping: dict, source_df: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    """Transform emission source provider data - create fresh table with user data only"""

    # Get the source column from mapping
    provider_mapping = next((v for k, v in mapping.items()
                           if k == 'ActivityEmissionSourceProviderID'), None)

    if not provider_mapping or 'source_column' not in provider_mapping:
        # Return empty DataFrame with correct schema if no mapping found
        return pd.DataFrame(columns=df.columns)
        
    source_column = provider_mapping['source_column']
    
    if source_column not in source_df.columns:
        # Return empty DataFrame with correct schema if source column not found
        return pd.DataFrame(columns=df.columns)
        
    # Get unique providers from source and create fresh records
    providers = source_df[source_column].dropna().unique()
    result_records = []
    
    for idx, provider in enumerate(providers, 1):
        new_record = {
            'ActivityEmissionSourceProviderID': idx,
            'ProviderName': provider,
            'created_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        result_records.append(new_record)
    
    # Create fresh DataFrame with user data only
    if result_records:
        result_df = pd.DataFrame(result_records)
        # Ensure all columns from dest_df are present
        for col in df.columns:
            if col not in result_df.columns:
                result_df[col] = None
        # Reorder columns to match destination schema
        result_df = result_df[df.columns]
        return result_df
    else:
        # Return empty DataFrame with correct schema if no providers found
        return pd.DataFrame(columns=df.columns)

def transform_unit(mapping: pd.DataFrame, source_df: pd.DataFrame, dest_df: pd.DataFrame, calc_method) -> pd.DataFrame:
    # Create fresh DataFrame with only user's unit data
    result_records = []
    
    if mapping['UnitID']['source_column'] is not None and mapping['UnitID']['source_column'] in source_df.columns and calc_method=='Consumption-based':
        # Get unique units from source_df and handle null values
        unique_units = source_df[mapping['UnitID']['source_column']].dropna().unique()
        
        # Create new records for each unique unit
        for idx, unit in enumerate(unique_units, 1):
            # Convert to string and skip empty values
            if isinstance(unit, (list, tuple)):
                unit = str(unit[0])  # Take first element if it's a sequence
            elif unit is not None:
                unit = str(unit)  # Convert to string if it's not None
            else:
                unit = ""  # Default to empty string if None
            
            new_record = {
                'UnitID': idx,
                'UnitName': unit,
                'created_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S'),
                'updated_at': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            result_records.append(new_record)
    
    # Create fresh DataFrame with user data only
    if result_records:
        result_df = pd.DataFrame(result_records)
        # Ensure all columns from dest_df are present
        for col in dest_df.columns:
            if col not in result_df.columns:
                result_df[col] = None
        # Reorder columns to match destination schema
        result_df = result_df[dest_df.columns]
        return result_df
    else:
        # Return empty DataFrame with correct schema if no units found or calc_method is not Consumption-based
        return pd.DataFrame(columns=dest_df.columns)
