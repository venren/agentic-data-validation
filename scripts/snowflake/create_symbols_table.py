import polars as pl
from utils import (
    load_config,
    get_snowflake_connection,
    create_table,
    load_table_data,
    map_column_names
)
from project_paths import get_data_file_path

def main():
    """Create and populate the symbols table in Snowflake."""
    try:
        # Load configurations
        snowflake_config = load_config('snowflake_config.json')
        schema_config = load_config('schemas/symbols_table.json')
        
        # Connect to Snowflake
        conn = get_snowflake_connection(snowflake_config)
        print("Connected to Snowflake successfully!")
        
        # Create table
        create_table(conn, schema_config)
        
        # Load symbols data from CSV
        data_path = get_data_file_path('symbols_valid_meta.csv')
        symbols_df = pl.read_csv(data_path)
        
        # Map column names to match Snowflake schema
        symbols_df = map_column_names(symbols_df, schema_config)
        
        # Load data into Snowflake
        load_table_data(conn, schema_config, symbols_df)
        
        conn.close()
        print("Connection closed.")
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()