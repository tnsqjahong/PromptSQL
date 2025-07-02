# Hebbian Data Agent

The Hebbian Data Agent is a Python library designed to interact with databases using natural language instructions. The agent translates natural language input into SQL queries, executes them against a database, and returns the results in a structured JSON format. It helps you rapidly build data-driven applications without needing to write complex SQL or define rigid API endpoints.

## Key Features

- **Natural Language to SQL**: Converts instructions written in plain language (e.g., English) into executable SQL queries.
- **Intelligent JSON Output**: Infers the desired JSON structure from the user's instruction, producing clean JSON without a predefined schema.
- **Direct Database Connection**: Securely connects to a PostgreSQL database to query data in real-time.
- **Simplified Development**: Streamlines backend development by removing the need for repetitive Data Access Layers (DALs) or defining API endpoints for each feature.

## How It Works

The Hebbian Data Agent leverages a Large Language Model (LLM) to understand user intent and the database schema.

1.  **Instruction**: A developer provides an instruction in natural language (e.g., "Show me the number of users who signed up in the last 7 days, grouped by day.").
2.  **Schema Analysis**: The agent analyzes the database schema to understand the available tables, columns, and relationships.
3.  **SQL Generation**: The LLM generates an appropriate SQL query based on the instruction and schema information.
4.  **Execution & Formatting**: The agent executes the generated query and formats the raw result from the database into a developer-friendly JSON object.

## Getting Started

### Prerequisites

- Python 3.9+
- A PostgreSQL database

### Installation

```bash
uv pip install hebbian-agent
```

### Basic Usage

Here is a simple example of how to use the Hebbian Data Agent.

```python
import os
from hebbian_agent import HebbianAgent

# Set up the database connection information
# It is recommended to load the URI from a secure source like environment variables.
db_uri = os.environ.get("DATABASE_URL", "postgresql://user:password@host:port/dbname")

# Create a HebbianAgent instance
agent = HebbianAgent(db_uri=db_uri)

# Define the query in natural language
instruction = "Show me the 5 most recent deals and their respective stages."

# Execute the query through the agent
json_result = agent.query(instruction=instruction)

# Print the result
print(json_result)
# {
#   "deals": [
#     {"name": "Deal A", "stage": "Prospecting"},
#     {"name": "Deal B", "stage": "Negotiation"},
#     ...
#   ]
# }
```
