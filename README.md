# Agentic Data Validation

A tool for performing intelligent, automated data validations in data lakehouse environments, specifically targeting Snowflake and Apache Iceberg implementations.

## Project Overview

This project aims to build an agentic tool that performs automated data validations in a modern data lakehouse architecture. It leverages:
- Snowflake for data warehousing
- Apache Iceberg for table format
- Snowflake Open Table Format for lakehouse implementation
- Large Language Models (LLMs) for validation generation
- Sample financial market data for testing and validation

### Goals
- Enable natural language driven data validations using LLMs
- Implement intelligent data validation patterns
- Automate data quality checks
- Demonstrate lakehouse capabilities using Snowflake and Apache Iceberg
- Provide reusable components for data validation workflows

## Framework Architecture

### Validation Agent
The ValidationAgent serves as the core orchestrator of the framework:
- Manages the validation workflow
- Coordinates between LLM and database systems
- Executes validation tools in sequence
- Handles error recovery and logging

### Validation Tools
The framework uses an extensible tool-based architecture:
- Base AbstractValidationTool class for common functionality
- Specialized tools for specific validation tasks
- Pluggable design for easy addition of new tools
- Built-in error handling and recovery

### LLM Integration
Natural language processing powered by LLMs (e.g., GPT-4):
- Converts natural language queries to SQL
- Understands table schemas and relationships
- Generates contextually aware validation logic
- Supports multiple validation patterns

### Database Integration
Seamless connection with modern data platforms:
- Snowflake connection management
- Schema-aware query generation
- Apache Iceberg table format support
- Efficient query execution and result handling

### Data Flow Architecture
```mermaid
graph TD
    subgraph Snowflake
        D[Financial Data]
        V[Validation Results]
    end
    
    subgraph "LLM Service"
        C[GitHub Copilot]
    end
    
    subgraph "Python Framework"
        A[Validation Agent]
        T[Validation Tools]
        Q[Query Executor]
    end

    D -->|Schema & Data| A
    A -->|Natural Language Query| C
    C -->|SQL Query| Q
    Q -->|Execute| D
    Q -->|Results| T
    T -->|Validation Status| V
```

### Validation Flow
```mermaid
graph TD
    A[Natural Language Query] --> B[Validation Agent]
    B --> C[LLM Interface]
    C --> D[SQL Generation]
    B --> E[Schema Loading]
    B --> F[Query Execution]
    F --> G[Snowflake/Iceberg]
    B --> H[Result Storage]
    H --> I[Validation Results]
```

## Setup and Configuration

### Prerequisites
- Python 3.11+
- Snowflake account with appropriate permissions
- Access to Kaggle API (for downloading sample data)

### Installation

1. Clone the repository:
```bash
git clone [your-repo-url]
cd agentic-data-validation
```

2. Create and activate virtual environment:
```bash
python -m venv .venv
source .venv/Scripts/activate  # Windows
# OR
source .venv/bin/activate      # Unix/MacOS
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure credentials and settings:

- Copy `config/snowflake_config.json.template` to `config/snowflake_config.json` and configure
- Copy `.env.template` to `.env` and add your API keys
- Configure validation patterns in `config/validation_queries.json`

## Quick Start Guide

### Basic Usage

1. Initialize the validation agent:
```python
from scripts.validation.agent import ValidationAgent
from scripts.validation.tools import SnowflakeValidationTool

# Create validation agent instance
agent = ValidationAgent()
```

2. Run a simple validation:
```python
# Using natural language query
result = agent.execute_validation(
    name="check_nulls",
    natural_query="Find all symbols where security name is null"
)

# Print validation results
print(f"Found {len(result.issues)} issues")
for issue in result.issues:
    print(f"- {issue}")
```

3. Run a predefined validation from config:
```python
# Run validation by name
result = agent.run_validation("check_duplicate_symbols")
```

### CLI Usage

Run validations from command line:
```bash
# Run single validation
python run_validations.py --name check_null_security_names

# Run all validations
python run_validations.py --all

# Run with custom query
python run_validations.py --query "Find symbols with price greater than 1000"
```

### Data Sources

#### Stock Market Dataset
The project uses financial market data from Kaggle as sample data for validation:
- Source: [Stock Market Dataset](https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset)
- Contains: Stock symbols, prices, and metadata
- Used for: Testing data validation patterns and demonstrating lakehouse capabilities

## System Architecture

```mermaid
flowchart TB
    subgraph Data["Data Layer"]
        style Data fill:#e6f3ff,stroke:#333,stroke-width:2px
        SF[(Snowflake DB)]
        VR[(Validation Results)]
    end

    subgraph Core["Core Framework"]
        style Core fill:#f9f9f9,stroke:#333,stroke-width:2px
        direction TB
        VA[Validation Agent]
        VT[Validation Tools]
        QE[Query Engine]
        
        VA --> VT
        VA --> QE
        VT --> QE
    end

    subgraph LLM["LLM Service"]
        style LLM fill:#fff5e6,stroke:#333,stroke-width:2px
        CO[GitHub Copilot]
        PG[Prompt Generator]
        
        CO --> PG
    end

    subgraph UI["User Interface"]
        style UI fill:#e6ffe6,stroke:#333,stroke-width:2px
        CLI[Command Line]
        API[Python API]
    end

    %% Connections between subgraphs
    CLI --> VA
    API --> VA
    VA <--> CO
    QE --> SF
    VT --> VR
    SF -- Schema --> VA
    
    %% Styling
    classDef default fill:#fff,stroke:#333,stroke-width:1px
    classDef database fill:#f9f2ff,stroke:#333,stroke-width:1px
        class SF,VR database
```

## Implementation Details
```
│   ├── snowflake_config.json      # Snowflake credentials (not in git)
│   ├── validation_queries.json    # Validation query definitions
│   └── schemas/                   # JSON schemas
│       ├── symbols_table.json     # Symbols table schema
│       └── validation_results.json # Results schema
├── data/
│   ├── stock-market-dataset.zip   # Downloaded dataset
│   └── symbols_valid_meta.csv     # Extracted symbols data
├── scripts/
│   ├── snowflake/                # Snowflake integration
│   │   ├── utils.py              # Common Snowflake operations
│   │   ├── project_paths.py      # Project path utilities
│   │   └── create_symbols_table.py # Table creation script
│   └── validation/               # Validation framework
│       ├── __init__.py           # Package initialization
│       ├── agent.py              # ValidationAgent implementation
│       ├── tools.py              # Validation tools
│       ├── prompts.py            # LLM prompt templates
│       ├── orchestrator.py       # Validation orchestration
│       ├── run_validations.py    # CLI execution script
│       └── validation_tool.py    # Tool base classes
├── run.py                        # Main execution script
├── requirements.txt              # Python dependencies
└── README.md                     # Documentation

### Component Details

#### Validation Framework (`scripts/validation/`)
- `agent.py`: Core ValidationAgent class that orchestrates the validation workflow
- `tools.py`: Collection of validation tools implementing specific checks
- `prompts.py`: LLM prompt templates for SQL generation and validation logic
- `orchestrator.py`: Manages the execution flow of validations
- `validation_tool.py`: Abstract base classes for validation tools
- `run_validations.py`: Command-line interface for running validations

#### Snowflake Integration (`scripts/snowflake/`)
- `utils.py`: Snowflake connection and query utilities
- `project_paths.py`: Project path management
- `create_symbols_table.py`: Table creation and initialization

#### Configuration (`config/`)
- `snowflake_config.json`: Database connection settings
- `validation_queries.json`: Validation query definitions
- `schemas/*.json`: JSON schemas for data structures
```

## Implementation Details

### Lakehouse Setup
Following the [Snowflake Open Table Format Guide](https://quickstarts.snowflake.com/guide/hands-on_with_apache_iceberg_and_snowflake_open_catalog/index.html#4) to:
1. Set up Snowflake environment
2. Implement Apache Iceberg tables
3. Configure open table format

### Data Loading Process
1. Download financial data from Kaggle
2. Load into Snowflake tables
3. Apply data validation rules
4. Generate validation reports

## Development Roadmap

### Completed
- [x] Initial project setup
- [x] Snowflake connection and configuration
- [x] Sample data ingestion
- [x] Data validation framework core
    - [x] Agent implementation
    - [x] Base validation tools
    - [x] LLM prompt templates
    - [x] Query orchestration
- [x] Configuration management
- [x] CLI interface

### In Progress
- [ ] Enhanced validation tools
    - [ ] Time series validations
    - [ ] Statistical checks
    - [ ] Data drift detection
- [ ] Apache Iceberg integration
    - [ ] Table format support
    - [ ] Schema evolution
    - [ ] Time travel queries

### Planned
- [ ] Advanced LLM Features
    - [ ] Multi-step validation chains
    - [ ] Validation pattern learning
    - [ ] Dynamic prompt optimization
- [ ] Monitoring & Reporting
    - [ ] Real-time validation dashboard
    - [ ] Notification system
    - [ ] Historical trend analysis
- [ ] CI/CD Integration
    - [ ] Automated testing pipeline
    - [ ] Validation as CI check
    - [ ] Deployment automation
- [ ] Performance Optimization
    - [ ] Query optimization
    - [ ] Parallel validation execution
    - [ ] Result caching

## Contributing

[Add contribution guidelines when ready]

## License

[Add license information]

## Acknowledgments

- [Stock Market Dataset](https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset) from Kaggle
- [Snowflake Open Table Format Guide](https://quickstarts.snowflake.com/guide/hands-on_with_apache_iceberg_and_snowflake_open_catalog/index.html)