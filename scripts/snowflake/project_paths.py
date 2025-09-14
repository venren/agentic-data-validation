"""Project path management utilities."""
from pathlib import Path

# Get the project root directory
PROJECT_ROOT = Path(__file__).parents[2].resolve()

# Define common project paths
PATHS = {
    'config': PROJECT_ROOT / 'config',
    'data': PROJECT_ROOT / 'data',
    'schemas': PROJECT_ROOT / 'config' / 'schemas',
    'scripts': PROJECT_ROOT / 'scripts',
}

def get_project_path(path_type: str) -> Path:
    if path_type not in PATHS:
        raise KeyError(f"Unknown path type: {path_type}. Valid types are: {list(PATHS.keys())}")
    return PATHS[path_type]

def get_data_file_path(filename: str) -> Path:
    return PATHS['data'] / filename

def get_config_file_path(filename: str) -> Path:
    return PATHS['config'] / filename

def get_schema_file_path(filename: str) -> Path:
    return PATHS['schemas'] / filename