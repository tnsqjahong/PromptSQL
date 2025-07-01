"""MCP HTTP client example using MCP SDK."""

import asyncio
import sys
import logging
from typing import Any
from urllib.parse import urlparse
from mcp.client.session import ClientSession
from mcp.client.sse import sse_client
from mcp.types import TextContent
from dotenv import load_dotenv
import os
import json

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

load_dotenv()

def print_items(name: str, result: Any) -> None:
    """Print items with formatting.

    Args:
        name: Category name (tools/resources/prompts)
        result: Result object containing items list
    """
    logger.info(f"Available {name}:")
    items = getattr(result, name)
    if items:
        for item in items:
            # Assuming item has name and description for consistent printing
            description = getattr(item, 'description', '')
            print(f"  - Name: {item.name}")
            if description:
                print(f"    Description: {description}")
    else:
        logger.info(f"No {name} available.")


async def main(server_url: str):
    """Connect to MCP server, call the 'run_analysis' tool with a specific output format, and print the result.

    Args:
        server_url: Full URL to SSE endpoint (e.g. http://localhost:8002/sse)
    """
    if urlparse(server_url).scheme not in ("http", "https"):
        logger.error("Error: Server URL must start with http:// or https://")
        sys.exit(1)

    try:
        logger.info(f"Attempting to connect to MCP server at: {server_url}")
        async with sse_client(server_url) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                logger.info("Successfully connected to MCP server at " + server_url)

                # --- Tool Calling Example with Output Formatting ---
                tool_name = "run_analysis"
                
                # Define the desired output structure for a CRM dashboard.
                # This schema must have top-level 'title', 'description', and 'type' keys
                # to be compatible with LangChain's .with_structured_output() method.
                # We are only asking for the 'deals' array, without any summary text.
                output_schema = {
                    "title": "CRMDealData",
                    "description": "A structured representation of CRM deal data, containing a list of deals.",
                    "type": "object",
                    "properties": {
                        "deals": {
                            "title": "Deals",
                            "description": "A list of deals with their details.",
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "deal_id": {"title": "Deal ID", "type": "string"},
                                    "customer_name": {"title": "Customer Name", "type": "string"},
                                    "owner_name": {"title": "Owner Name", "type": "string"},
                                    "stage": {"title": "Stage", "type": "string"},
                                    "deal_value": {"title": "Deal Value", "type": "number"},
                                },
                                "required": ["deal_id", "customer_name", "owner_name", "stage", "deal_value"]
                            }
                        }
                    },
                    "required": ["deals"]
                }

                tool_args = {
                    "user_query": "Show me all deals, including the customer's name, the deal's owner, the current stage, and the calculated value of the deal. The final output must only contain the list of deals.",
                    "database_uri": os.getenv("DATABASE_URI"),
                    "output_schema": output_schema,
                }

                logger.info(f"Calling tool '{tool_name}' and requesting a specific JSON output format.")

                try:
                    result = await session.call_tool(tool_name, tool_args)
                    logger.info("Successfully received response from the tool.")

                    # Extract and print the text content from the response
                    if result.content and isinstance(result.content[0], TextContent):
                        print("\n--- Server Response (JSON) ---")
                        # The response should be a JSON string, try to parse and pretty-print it
                        try:
                            parsed_json = json.loads(result.content[0].text)
                            print(json.dumps(parsed_json, indent=2))
                        except json.JSONDecodeError:
                            print(result.content[0].text) # Print as-is if not valid JSON
                        print("------------------------------\n")
                    else:
                        logger.warning("Received a response, but it contains no text content.")
                        print(f"Full response object: {result}")

                except Exception as tool_error:
                    logger.error(f"An error occurred while calling the tool '{tool_name}': {tool_error}", exc_info=True)
                    sys.exit(1)

    except Exception as e:
        logger.error(f"Error connecting to server: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: uv run python agent/test_client.py <server_url>")
        print("Example: uv run python agent/test_client.py http://localhost:8002/sse")
        sys.exit(1)

    asyncio.run(main(sys.argv[1])) 