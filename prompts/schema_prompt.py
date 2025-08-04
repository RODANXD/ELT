import pandas as pd
import logging
import numpy as np


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("gpt_prompt")

def build_prompt(source_columns, dest_schema, source_table_name,calc_method, activity_cat , activity_sub_cat):
    """
    Build a GPT prompt for environmental ETL data mapping, specifically for expense-based consumption.
    
    Parameters:
    - source_columns: list of column names (strings) from the source sheet
    - dest_schema: dict of table metadata:
        - "columns": list of column names
        - "datatypes": list of datatypes
        - "primary_key": primary key string
    - source_table_name: name of the source sheet/table
    """
    logger.info(f"Building prompt for source table: {source_table_name}")

    # Step 1: Build Destination Schema Description
    schema_lines = []
    for table, metadata in dest_schema.items():
        cols = metadata.get("columns", [])
        dtypes = metadata.get("datatypes", [])
        pk = metadata.get("primary_key", None)

        if dtypes and len(dtypes) == len(cols):
            cols_typed = [f"{col} ({dtype})" for col, dtype in zip(cols, dtypes)]
        else:
            cols_typed = cols

        cols_str = ", ".join(cols_typed)
        pk_str = f"PK: {pk}" if pk else "PK: <none>"

        if table.lower() != "sysdiagrams":
            schema_lines.append(f"{table} ({cols_str})\n{pk_str}")

    schema_block = "\n\n".join(schema_lines)

    # Step 2: Source Columns
    source_cols_str = ", ".join(source_columns)

    # Step 3: Hardcoded PK & User Input Info
    pk_note = """
                      a) PK is autoincrement value so no mapping

                      add them in output like
                      {
                        "PK": {
                          "source_column": "null",
                          "transformation": auto incremental value,
                          "relation": "null"
                        },
                      }
                      """

    user_input_note = """
                      b) 4 direct user input from UI : (fixed input -> below fact column)
                        companyID, countryID, activitycategoryID, activitysubcategoryID

                      Note: above columns are fixed mapping, no need to map from src columns again

                      add them in output like
                      {
                        "companyID": {
                          "source_column": "user_input",
                          "transformation": find company id from userinput,
                          "relation": "<DimTable.PK->FactTable_FK>"
                        },
                      }
                      """

# Replace the existing mapping_note with this version:
    mapping_note = f"""
                    c) company, country, activitycategory, activitysubcategory these are mapped now
                      for other fact columns try to map rest best suitable source column

                    condition: we have 2 calculation types: consumption or expense based
                    this time it is = {calc_method}

                    NOTE: Incase of other ids INTELLIGENT SEMANTIC MAPPING BASED ON BUSINESS UNDERSTANDING IS REQUIRED HERE
                    for example  sourceproviderid can match to expenseaccountname  
                                unit can match to unitid etc
                  
                    In both cases we have to direct map 'PaidAmount' 

                    Incase of expense based example:
                      "ConsumptionAmount": {{
                          "source_column": "<TickectPrice> or null",
                          "consumption_type": "Currency",
                          "transformation": "null",          
                          "relation": "null"
                      }}

                    Incase of consumption based - fact column 'ConsumptionAmount' need to be mapped properly
                    add type among these ['Distance','Energy','Fuel','Heating','Electricity','Days']'   
                    Condition : here activity category = {activity_cat} and activity sub category = {activity_sub_cat}

                    example 1:
                      "ConsumptionAmount": {{
                          "source_column": "HotelStays/ null",
                          "consumption_type": "Days",
                          "transformation": "<logic if there is no  src column to find date `from` and `to`>",          
                          "relation": "null"
                      }}
                    example 2:
                       "ConsumptionAmount": {{
                          "source_column": "MileageDistance",
                          "consumption_type": "Distance",
                          "transformation": "<logic - if there is no src column to find distance `departure column` and `arrival column`>",          
                          "relation": "null"
                      }}

                    similarly understand and map energy , fuel , heating , electricity  

                    Special handling for Air Travel distances:
                    If the activity involves air travel, map ConsumptionAmount like this:
                    
                    "ConsumptionAmount": {{
                    "source_column": null,
                    "origin_column": "origin",
                    "destination_column": "destination", 
                    "consumption_type": "Distance",
                    "transformation": "calculate distance between airports using GPT (if origin == destination, return 0)",
                    "relation": null
                }}

                    
                    The origin and destination columns should contain IATA airport codes
                    (e.g., CDG for Paris Charles de Gaulle, HND for Tokyo Haneda)
                    """


    null_mapping_note = """
                        d) if no matching mapping, map fact columns to null and all other values to null
                        """

    output_instruction = """
        Output Instructions:

        - Always include all columns required by the destination schema, even if the mapping is null.
        - For each column, ensure the output type matches the schema exactly (e.g., 'varchar' for strings, 'int' for integers).
        - If no suitable source column exists, map the column to null.
        - Do not omit any required columns.
        - Return only the required JSON FACT SCHEMA, structured as follows:
        missing mapping columns should be populated with null

        ```json
        {
          "fact_column": {
            "source_column": "<mapped_column_from_source> or <null>",
            "transformation": <transformation required> or <null>,
            "relation": "<DimTable.PK->FactTable_FK> or <null>"
          }
        }
        ```
        """
    # Step 4: Final Prompt
    prompt = f"""System: You are an expert data-mapping assistant for environmental ETL. You will be given the destination schema and a source sheet. Your job is to output only the required JSON mapping between the source sheet and destination schema fields.


    STEP 1
    Understand and establish relationships between the following dimension tables, based on their primary keys (PK):

    Destination Schema (Dimensions + Fact Table):
    {schema_block}

    STEP 2
    Establish the same PK–FK relationship between dimension tables and the fact table FE1\_EmissionActivityData. Example:
    FE1\_EmissionActivityData.DateKey → D\_Date.DateKey

    STEP 3: Mapping

    Source Sheet: {source_table_name}
    Columns include:
    Columns: {source_cols_str}

    {pk_note}
    {user_input_note}
    {mapping_note}
    {null_mapping_note}
    {output_instruction}

    """
    logger.info("Prompt built successfully.")
    logger.info(f"PROMPT:\n{prompt}")
    return prompt

def enforce_schema(df, schema):
    # Add missing columns
    for col, dtype in zip(schema['columns'], schema['datatypes']):
        if col not in df.columns:
            df[col] = np.nan
        # Convert type
        if dtype.lower() == 'varchar':
            df[col] = df[col].astype(str)
        elif dtype.lower() in ['int', 'integer', 'bigint', 'smallint']:
            df[col] = pd.to_numeric(df[col], errors='coerce').astype('Int64')
        # Add more type conversions as needed

    # Remove extra columns
    df = df[schema['columns']]
    return df
