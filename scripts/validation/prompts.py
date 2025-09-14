"""
Collection of prompts used for validation query generation.
"""

SQL_EXPERT_SYSTEM_PROMPT = "You are a SQL expert that converts natural language to SQL queries."

def get_sql_generation_prompt(schema_context: str, query: str) -> str:
    """Generate prompt for SQL query generation."""
    return f"""Given these table schemas:

{schema_context}

Convert this natural language query to SQL:
"{query}"

Respond with only the SQL query, no explanations."""

def format_schema_context(schemas: dict) -> str:
    """Format schema information for prompt context."""
    context = "Available tables and their schemas:\n"
    for table_name, schema in schemas.items():
        context += f"\nTable: {table_name}\nColumns:\n"
        for col in schema['columns']:
            context += f"- {col['name']} ({col['type']})\n"
    return context