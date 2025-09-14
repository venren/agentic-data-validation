import json
import logging
from pathlib import Path
from typing import List, Dict
from .validation_tool import ValidationTool

logger = logging.getLogger(__name__)

class ValidationOrchestrator:
    def __init__(self, config_path: str = None, schema_path: str = None):
        """Initialize the ValidationOrchestrator."""
        self.config_path = config_path or str(Path(__file__).parent.parent.parent / 'config' / 'snowflake_config.json')
        self.schema_path = schema_path or str(Path(__file__).parent.parent.parent / 'config' / 'schemas')
        self.validation_tool = ValidationTool(schema_path=self.schema_path)
        self.validation_tool.connect(self.config_path)
    
    def load_validation_queries(self, queries_path: str) -> List[Dict]:
        """Load validation queries from a JSON configuration file."""
        with open(queries_path) as f:
            return json.load(f)
    
    def run_validations(self, queries_path: str) -> List[Dict]:
        """Run all validations from the specified queries file."""
        queries = self.load_validation_queries(queries_path)
        results = []
        
        for query in queries:
            logger.info(f"Executing validation: {query['name']}")
            result = self.validation_tool.execute_validation(
                name=query['name'],
                natural_query=query['query']
            )
            results.append(result)
            logger.info(f"Validation {query['name']} completed with status: {result['status']}")
        
        return results
    
    def run_single_validation(self, name: str, natural_query: str) -> Dict:
        """Run a single validation query."""
        logger.info(f"Executing validation: {name}")
        result = self.validation_tool.execute_validation(
            name=name,
            natural_query=natural_query
        )
        logger.info(f"Validation {name} completed with status: {result['status']}")
        return result