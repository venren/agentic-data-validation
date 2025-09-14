from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import json
from pathlib import Path

@dataclass
class ValidationContext:
    """Context object for validation execution"""
    schema_path: str
    config_path: str
    table_schemas: Dict[str, Any]
    connection: Any = None

@dataclass
class ValidationResult:
    """Structured validation result"""
    validation_id: str
    name: str
    status: str
    query: str
    generated_sql: Optional[str] = None
    result_count: Optional[int] = None
    error_message: Optional[str] = None
    execution_time: float = 0.0
    result_details: Optional[Dict] = None

class BaseTool(ABC):
    """Base class for validation tools"""
    
    @abstractmethod
    def execute(self, **kwargs) -> Any:
        """Execute the tool's primary function"""
        pass

class SchemaLoadingTool(BaseTool):
    """Tool for loading and managing schema information"""
    
    def execute(self, schema_path: str) -> Dict[str, Any]:
        """Load all schema files from the given path"""
        schemas = {}
        schema_dir = Path(schema_path)
        
        for schema_file in schema_dir.glob('*.json'):
            if schema_file.name != 'validation_results.json':
                with open(schema_file) as f:
                    schema = json.load(f)
                    schemas[schema['table_name']] = schema
        
        return schemas

class ValidationQueryTool(BaseTool):
    """Tool for loading and parsing validation queries"""
    
    def execute(self, query_path: str) -> List[Dict[str, str]]:
        """Load validation queries from configuration"""
        with open(query_path) as f:
            config = json.load(f)
            return config.get('validation_queries', [])

class ConnectionTool(BaseTool):
    """Tool for managing database connections"""
    
    def execute(self, config_path: str) -> Any:
        """Create and return a database connection"""
        # Import here to allow flexibility in database provider
        from ..snowflake.utils import load_config, get_snowflake_connection
        
        config = load_config(config_path)
        return get_snowflake_connection(config)

class QueryGenerationTool(BaseTool):
    """Tool for generating SQL from natural language"""
    
    def execute(self, 
                natural_query: str,
                context: ValidationContext,
                model: str = "gpt-4",
                **kwargs) -> str:
        """Generate SQL query using LLM"""
        import openai
        from .prompts import (
            SQL_EXPERT_SYSTEM_PROMPT,
            format_schema_context,
            get_sql_generation_prompt
        )
        
        # Prepare schema context and prompt
        schema_context = format_schema_context(context.table_schemas)
        prompt = get_sql_generation_prompt(schema_context, natural_query)
        
        # Get LLM response
        response = openai.ChatCompletion.create(
            model=model,
            messages=[
                {"role": "system", "content": SQL_EXPERT_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ]
        )
        
        return response.choices[0].message.content.strip()

class ValidationExecutionTool(BaseTool):
    """Tool for executing validation queries"""
    
    def execute(self, 
                sql_query: str,
                context: ValidationContext,
                **kwargs) -> Dict[str, Any]:
        """Execute a SQL query and return results"""
        try:
            with context.connection.cursor() as cursor:
                cursor.execute(sql_query)
                results = cursor.fetchall()
                return {
                    "status": "SUCCESS",
                    "result_count": len(results),
                    "results": results,
                    "error": None
                }
        except Exception as e:
            return {
                "status": "ERROR",
                "result_count": None,
                "results": None,
                "error": str(e)
            }

class ResultStorageTool(BaseTool):
    """Tool for storing validation results"""
    
    def execute(self, 
                result: ValidationResult,
                context: ValidationContext) -> None:
        """Store validation result in database"""
        from datetime import datetime
        
        insert_sql = """
        INSERT INTO VALIDATION_RESULTS (
            VALIDATION_ID, VALIDATION_NAME, VALIDATION_QUERY, NATURAL_LANGUAGE_QUERY,
            STATUS, RESULT_COUNT, ERROR_MESSAGE, EXECUTION_TIME, CREATED_AT
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        with context.connection.cursor() as cursor:
            cursor.execute(insert_sql, (
                result.validation_id,
                result.name,
                result.generated_sql,
                result.query,
                result.status,
                result.result_count,
                result.error_message,
                result.execution_time,
                datetime.utcnow()
            ))
            context.connection.commit()