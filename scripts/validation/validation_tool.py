import json
import logging
import uuid
from datetime import datetime
from typing import Dict, Optional
import time
import openai
from pathlib import Path

from snowflake.connector import SnowflakeConnection
from ..snowflake.utils import load_config, get_snowflake_connection

logger = logging.getLogger(__name__)

class ValidationTool:
    def __init__(self, schema_path: str = None):
        """Initialize ValidationTool with schema path."""
        self.schema_path = Path(schema_path) if schema_path else Path(__file__).parent.parent.parent / 'config' / 'schemas'
        self.conn = None
        self._load_schemas()
    
    def _load_schemas(self):
        """Load all schema files from the schema directory."""
        self.schemas = {}
        for schema_file in self.schema_path.glob('*.json'):
            if schema_file.name != 'validation_results.json':
                with open(schema_file) as f:
                    schema = json.load(f)
                    self.schemas[schema['table_name']] = schema
    
    def connect(self, config_path: str):
        """Establish Snowflake connection."""
        config = load_config(config_path)
        self.conn = get_snowflake_connection(config)
    
    def _generate_sql_query(self, natural_query: str) -> str:
        """Generate SQL query from natural language using LLM."""
        # Prepare context with schema information
        schema_context = "Available tables and their schemas:\n"
        for table_name, schema in self.schemas.items():
            schema_context += f"\nTable: {table_name}\nColumns:\n"
            for col in schema['columns']:
                schema_context += f"- {col['name']} ({col['type']})\n"
        
        # Create prompt for LLM
        prompt = f"""Given these table schemas:

{schema_context}

Convert this natural language query to SQL:
"{natural_query}"

Respond with only the SQL query, no explanations."""

        # Call OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a SQL expert that converts natural language to SQL queries."},
                {"role": "user", "content": prompt}
            ]
        )
        
        return response.choices[0].message.content.strip()
    
    def _store_validation_result(self, validation_id: str, name: str, natural_query: str, 
                               sql_query: str, status: str, result_count: Optional[int] = None, 
                               error_message: Optional[str] = None, execution_time: float = 0.0):
        """Store validation result in the validation_results table."""
        insert_sql = """
        INSERT INTO VALIDATION_RESULTS (
            VALIDATION_ID, VALIDATION_NAME, VALIDATION_QUERY, NATURAL_LANGUAGE_QUERY,
            STATUS, RESULT_COUNT, ERROR_MESSAGE, EXECUTION_TIME, CREATED_AT
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        with self.conn.cursor() as cursor:
            cursor.execute(insert_sql, (
                validation_id, name, sql_query, natural_query,
                status, result_count, error_message, execution_time,
                datetime.utcnow()
            ))
            self.conn.commit()
    
    def execute_validation(self, name: str, natural_query: str) -> Dict:
        """Execute a validation query and store results."""
        validation_id = str(uuid.uuid4())
        start_time = time.time()
        
        try:
            # Generate SQL from natural language
            sql_query = self._generate_sql_query(natural_query)
            
            # Execute the validation query
            with self.conn.cursor() as cursor:
                cursor.execute(sql_query)
                results = cursor.fetchall()
                result_count = len(results)
                status = "SUCCESS"
                error_message = None
                
        except Exception as e:
            status = "ERROR"
            error_message = str(e)
            result_count = None
            sql_query = None
        
        execution_time = time.time() - start_time
        
        # Store the results
        self._store_validation_result(
            validation_id=validation_id,
            name=name,
            natural_query=natural_query,
            sql_query=sql_query,
            status=status,
            result_count=result_count,
            error_message=error_message,
            execution_time=execution_time
        )
        
        return {
            "validation_id": validation_id,
            "name": name,
            "status": status,
            "result_count": result_count,
            "error_message": error_message,
            "execution_time": execution_time
        }