import os
import logging
from pathlib import Path
from dotenv import load_dotenv
from scripts.validation.agent import ValidationAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def setup_environment():
    """Setup environment variables and OpenAI configuration."""
    # Load environment variables from .env file
    load_dotenv()
    
    # Configure OpenAI
    import openai
    openai.api_key = os.getenv('OPENAI_API_KEY')
    if not openai.api_key:
        raise ValueError("OPENAI_API_KEY environment variable is not set")

def main():
    """Run the validation process."""
    try:
        # Setup environment
        setup_environment()
        
        # Initialize validation agent
        agent = ValidationAgent()
        
        # Get path to validation queries
        queries_path = str(Path(__file__).parent / 'config' / 'validation_queries.json')
        
        # Run all validations
        logger.info("Starting validation run...")
        results = agent.run_validations(queries_path)
        
        # Log results
        logger.info("\nValidation Results Summary:")
        logger.info("-" * 50)
        
        success_count = sum(1 for r in results if r.status == 'SUCCESS')
        error_count = sum(1 for r in results if r.status == 'ERROR')
        
        for result in results:
            status_icon = "✓" if result.status == 'SUCCESS' else "✗"
            logger.info(f"\n{status_icon} Validation: {result.name}")
            logger.info(f"Status: {result.status}")
            
            if result.error_message:
                logger.error(f"Error: {result.error_message}")
            
            if result.result_count is not None:
                logger.info(f"Found {result.result_count} issues")
                if result.result_details and result.result_count > 0:
                    logger.info("Sample results:")
                    for row in result.result_details[:3]:
                        logger.info(f"  {row}")
            
            logger.info(f"Execution time: {result.execution_time:.2f}s")
            if result.generated_sql:
                logger.debug(f"Generated SQL:\n{result.generated_sql}")
        
        logger.info("\n" + "=" * 50)
        logger.info(f"Total validations: {len(results)}")
        logger.info(f"Successful: {success_count}")
        logger.info(f"Failed: {error_count}")
        logger.info("=" * 50)
        
    except Exception as e:
        logger.error(f"Error running validations: {str(e)}", exc_info=True)
        raise

if __name__ == "__main__":
    main()