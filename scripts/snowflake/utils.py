import json
import logging
import traceback
from snowflake.connector import connect
from project_paths import get_config_file_path, get_schema_file_path

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.DEBUG)
console_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
logger.addHandler(console_handler)

def load_config(file_name: str) -> dict:
    """Load configuration from JSON file."""
    if file_name.startswith('schemas/'):
        config_path = get_schema_file_path(file_name.replace('schemas/', ''))
    else:
        config_path = get_config_file_path(file_name)
    with open(config_path) as f:
        return json.load(f)

def get_snowflake_connection(config: dict):
    """Create a Snowflake connection using configuration."""
    required_keys = ['account', 'user', 'password', 'warehouse', 'database', 'schema', 'role']
    missing_keys = [key for key in required_keys if key not in config]
    if missing_keys:
        raise ValueError(f"Missing config keys: {', '.join(missing_keys)}")
    
    return connect(
        account=config['account'],
        user=config['user'],
        password=config['password'],
        warehouse=config['warehouse'],
        database=config['database'],
        schema=config['schema'],
        role=config['role']
    )

def map_column_names(df, schema_config: dict):
    """Map DataFrame column names to Snowflake schema column names."""
    column_mapping = {}
    schema_columns = {col['name'].lower(): col['name'] for col in schema_config['columns']}
    
    for csv_col in df.columns:
        schema_col = csv_col.lower().replace(' ', '_')
        if schema_col in schema_columns:
            column_mapping[csv_col] = schema_columns[schema_col]
    
    return df.rename(column_mapping)

def generate_create_table_sql(schema_config: dict) -> str:
    """Generate CREATE TABLE SQL from schema configuration."""
    columns = []
    for col in schema_config['columns']:
        nullable = "NULL" if col.get('nullable', True) else "NOT NULL"
        # Quote the column name to preserve case
        quoted_name = f'"{col["name"]}"'
        columns.append(f"{quoted_name} {col['type']} {nullable}")
    
    if 'primary_key' in schema_config:
        # Quote primary key columns
        quoted_pk = [f'"{pk}"' for pk in schema_config['primary_key']]
        columns.append(f"PRIMARY KEY ({', '.join(quoted_pk)})")
    
    columns_sql = ",\n        ".join(columns)
    # Quote the table name as well
    return f"""
    CREATE TABLE IF NOT EXISTS "{schema_config['table_name']}" (
        {columns_sql}
    )
    """

def create_table(conn, schema_config: dict) -> None:
    """Create the table in Snowflake using schema configuration."""
    try:
        if not isinstance(schema_config, dict):
            raise ValueError("schema_config must be a dictionary")
        if 'table_name' not in schema_config:
            raise ValueError("schema_config must contain 'table_name'")
        if 'columns' not in schema_config or not schema_config['columns']:
            raise ValueError("schema_config must contain non-empty 'columns' list")
            
        create_table_sql = generate_create_table_sql(schema_config)
        logger.debug("Executing SQL:\n%s", create_table_sql)
        
        with conn.cursor() as cursor:
            cursor.execute(create_table_sql)
            logger.info("Table %s created successfully!", schema_config['table_name'])
    except Exception as e:
        error_msg = f"Failed to create table {schema_config.get('table_name', 'unknown')}"
        logger.error("%s: %s", error_msg, str(e))
        logger.error("Stack trace:\n%s", traceback.format_exc())
        raise type(e)(f"{error_msg}: {str(e)}") from e

def _map_csv_to_schema_columns(df, schema_columns):
    """Map CSV columns to schema columns handling common naming patterns."""
    csv_columns = df.columns
    column_mapping = {}
    
    for schema_col in schema_columns:
        variants = [
            schema_col,
            schema_col.replace('_', ' '),
            schema_col.replace(' ', '_'),
            schema_col.upper(),
            schema_col.lower(),
            schema_col.title()
        ]
        
        for variant in variants:
            if variant in csv_columns:
                column_mapping[variant] = schema_col
                break
        else:
            raise ValueError(f"Cannot map schema column '{schema_col}' to any CSV column")
    
    return column_mapping

def load_table_data(conn, schema_config: dict, df) -> None:
    """Load data from Polars DataFrame to Snowflake table."""
    try:
        # Validate inputs
        if not isinstance(schema_config, dict):
            raise ValueError("schema_config must be a dictionary")
        if 'table_name' not in schema_config:
            raise ValueError("schema_config must contain 'table_name'")
        if 'columns' not in schema_config or not schema_config['columns']:
            raise ValueError("schema_config must contain non-empty 'columns' list")
        if df is None or df.shape[0] == 0:
            raise ValueError("DataFrame is empty or None")
            
        columns = [col['name'] for col in schema_config['columns']]
        logger.info(f"Processing data load for table: {schema_config['table_name']}")
        logger.debug("Input DataFrame shape: %s", df.shape)
        logger.debug("Expected columns: %s", columns)
        
        try:
            column_mapping = _map_csv_to_schema_columns(df, columns)
            df = df.rename(column_mapping)
            df = df.select(columns)
            records = df.rows()
            
            if not records:
                raise ValueError("No records to insert after column mapping")
                
            if len(records[0]) != len(columns):
                raise ValueError(
                    f"Column count mismatch: schema expects {len(columns)} columns "
                    f"({', '.join(columns)}), but data has {len(records[0])} columns "
                    f"({', '.join(df.columns)})"
                )
            
            # Quote all column names to preserve case
            quoted_columns = [f'"{col}"' for col in columns]
            placeholders = ", ".join(["%s"] * len(columns))
            insert_sql = f"""
            INSERT INTO "{schema_config['table_name']}" 
            ({', '.join(quoted_columns)}) 
            VALUES ({placeholders})
            """
            logger.debug("Insert SQL template:\n%s", insert_sql)
            
            with conn.cursor() as cursor:
                cursor.executemany(insert_sql, records)
                conn.commit()
                logger.info("Successfully loaded %d records into %s", len(records), schema_config['table_name'])
                
        except Exception as e:
            error_msg = f"Error processing data for table {schema_config['table_name']}"
            logger.error("%s: %s", error_msg, str(e))
            logger.error("Stack trace:\n%s", traceback.format_exc())
            if 'cursor' in locals():
                conn.rollback()
            raise type(e)(f"{error_msg}: {str(e)}") from e
            
    except Exception as e:
        error_msg = f"Failed to load data into table {schema_config.get('table_name', 'unknown')}"
        logger.error("%s: %s", error_msg, str(e))
        logger.error("Stack trace:\n%s", traceback.format_exc())
        raise type(e)(f"{error_msg}: {str(e)}") from e