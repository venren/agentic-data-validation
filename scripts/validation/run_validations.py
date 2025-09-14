import os
import logging
from pathlib import Path
from .agent import ValidationAgent

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    """Run data validations."""
    try:
        # Initialize validation agent
        agent = ValidationAgent()
        
        # Get path to validation queries
        queries_path = str(Path(__file__).parent.parent.parent / 'config' / 'validation_queries.json')
        
        # Run all validations
        logger.info("Starting validation run...")
        results = agent.run_validations(queries_path)
        
        # Log results
        logger.info("\nValidation Results:")
        for result in results:
            status_icon = "✓" if result.status == 'SUCCESS' else "✗"
            logger.info(f"{status_icon} {result.name}: {result.status}")
            if result.error_message:
                logger.error(f"  Error: {result.error_message}")
            if result.result_count is not None:
                logger.info(f"  Found {result.result_count} issues")
                if result.result_details:
                    logger.info("  Sample results:")
                    for row in result.result_details[:3]:
                        logger.info(f"    {row}")
            logger.info(f"  Execution time: {result.execution_time:.2f}s")
            if result.generated_sql:
                logger.debug(f"  Generated SQL:\n{result.generated_sql}\n")
        
    except Exception as e:
        logger.error(f"Error running validations: {str(e)}")
        raise

if __name__ == "__main__":
    main()