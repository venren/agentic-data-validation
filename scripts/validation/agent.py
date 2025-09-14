import uuid
import time
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging
from .tools import (
    ValidationContext,
    ValidationResult,
    SchemaLoadingTool,
    ValidationQueryTool,
    ConnectionTool,
    QueryGenerationTool,
    ValidationExecutionTool,
    ResultStorageTool
)

logger = logging.getLogger(__name__)

class ValidationAgent:
    """Agent for orchestrating data validations using configurable tools"""
    
    def __init__(self, 
                 config_path: Optional[str] = None,
                 schema_path: Optional[str] = None):
        """Initialize the validation agent with tools"""
        self.config_path = config_path or str(Path(__file__).parent.parent.parent / 'config' / 'snowflake_config.json')
        self.schema_path = schema_path or str(Path(__file__).parent.parent.parent / 'config' / 'schemas')
        
        # Initialize tools
        self.tools = {
            'schema_loader': SchemaLoadingTool(),
            'query_loader': ValidationQueryTool(),
            'connection': ConnectionTool(),
            'query_generator': QueryGenerationTool(),
            'executor': ValidationExecutionTool(),
            'result_storage': ResultStorageTool()
        }
        
        # Initialize context
        self.context = self._initialize_context()
    
    def _initialize_context(self) -> ValidationContext:
        """Set up validation context with schemas and connection"""
        # Load schemas
        schemas = self.tools['schema_loader'].execute(self.schema_path)
        
        # Create connection
        connection = self.tools['connection'].execute(self.config_path)
        
        return ValidationContext(
            schema_path=self.schema_path,
            config_path=self.config_path,
            table_schemas=schemas,
            connection=connection
        )
    
    def execute_validation(self, name: str, natural_query: str) -> ValidationResult:
        """Execute a single validation"""
        validation_id = str(uuid.uuid4())
        start_time = time.time()
        
        try:
            # Generate SQL
            sql_query = self.tools['query_generator'].execute(
                natural_query=natural_query,
                context=self.context
            )
            
            # Execute validation
            execution_result = self.tools['executor'].execute(
                sql_query=sql_query,
                context=self.context
            )
            
            # Create result object
            result = ValidationResult(
                validation_id=validation_id,
                name=name,
                status=execution_result['status'],
                query=natural_query,
                generated_sql=sql_query,
                result_count=execution_result['result_count'],
                error_message=execution_result['error'],
                execution_time=time.time() - start_time,
                result_details=execution_result.get('results')
            )
            
            # Store result
            self.tools['result_storage'].execute(
                result=result,
                context=self.context
            )
            
            return result
            
        except Exception as e:
            error_result = ValidationResult(
                validation_id=validation_id,
                name=name,
                status="ERROR",
                query=natural_query,
                error_message=str(e),
                execution_time=time.time() - start_time
            )
            
            # Try to store error result
            try:
                self.tools['result_storage'].execute(
                    result=error_result,
                    context=self.context
                )
            except Exception:
                logger.exception("Failed to store error result")
            
            return error_result
    
    def run_validations(self, queries_path: str) -> List[ValidationResult]:
        """Run all validations from a configuration file"""
        # Load validation queries
        queries = self.tools['query_loader'].execute(queries_path)
        results = []
        
        for query in queries:
            logger.info(f"Executing validation: {query['name']}")
            result = self.execute_validation(
                name=query['name'],
                natural_query=query['query']
            )
            results.append(result)
            logger.info(f"Validation {query['name']} completed with status: {result.status}")
        
        return results
    
    def add_tool(self, name: str, tool: Any) -> None:
        """Add or replace a tool in the agent's toolkit"""
        self.tools[name] = tool
    
    def get_tool(self, name: str) -> Any:
        """Get a tool from the agent's toolkit"""
        return self.tools.get(name)