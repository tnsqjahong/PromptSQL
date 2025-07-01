import asyncio
import json
import logging
import os
import signal
from typing import Any
import argparse
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode

import mcp.types as types
from dotenv import load_dotenv
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.server.fastmcp import FastMCP
from openai import AsyncOpenAI
from pydantic import Field

# LangChain and LangGraph specific imports
from langchain_mcp_adapters.tools import load_mcp_tools
from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate

# Initialize logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)
load_dotenv()

# Initialize FastMCP for our new agent server
mcp = FastMCP("hebbian-data-agent")

# Global shutdown flag
shutdown_in_progress = False


def format_text_response(text: Any) -> list[types.TextContent]:
    """Formats a string into a standard MCP text response."""
    return [types.TextContent(type="text", text=str(text))]


def format_error_response(error: str) -> list[types.TextContent]:
    """Formats an error string into a standard MCP error response."""
    logger.error(f"Error response: {error}")
    return format_text_response(f"Error: {error}")


@mcp.tool(
    description="Fetches data from a database using a natural language instruction and returns it in a specified JSON format."
)
async def fetch_db(
    instruction: str = Field(
        description="The natural language instruction for what data to fetch. For example: 'list all schemas' or 'find the top 5 largest tables'."
    ),
    db_uri: str = Field(description="The connection URI for the PostgreSQL database."),
    output_schema: dict | None = Field(
        default=None,
        description="A JSON Schema that defines the desired output format. The agent will structure its final answer to conform to this schema. This is useful for returning structured data to a front-end application, such as providing a list of orders for a dashboard."
    )
) -> list[types.TextContent]:
    """
    This tool orchestrates the process of:
    1. Taking a user's natural language instruction and DB config.
    2. Starting the postgres-mcp server as a subprocess.
    3. Loading its tools into a LangChain-compatible format.
    4. Using a LangGraph ReAct agent to answer the query using the loaded tools.
    5. If an output schema is provided, the final answer is formatted accordingly.
    6. Returning the final answer from the agent.
    """
    logger.info(f"Received data fetch request for instruction: '{instruction}' using LangGraph agent.")

    openai_api_key = os.getenv("OPENAI_API_KEY")
    logger.info(f"OPENAI_API_KEY: {openai_api_key}")
    if not openai_api_key:
        return format_error_response("OPENAI_API_KEY not found in environment variables.")

    # Add search_path=public to the database URI to focus on the public schema
    try:
        parsed_uri = urlparse(db_uri)
        query_params = parse_qs(parsed_uri.query)
        # The option '-c search_path=public' sets the search_path for the connection
        query_params['options'] = query_params.get('options', []) + ['-c search_path=public']
        # urlencode with doseq=True handles multiple values for the same key
        new_query = urlencode(query_params, doseq=True)
        
        # Reconstruct the URI
        safe_database_uri = urlunparse(
            (parsed_uri.scheme, parsed_uri.netloc, parsed_uri.path, parsed_uri.params, new_query, parsed_uri.fragment)
        )
    except Exception as e:
        logger.error(f"Failed to modify db_uri: {e}")
        # Fallback to original URI if parsing fails
        safe_database_uri = db_uri

    server_params = StdioServerParameters(
        command="uv",
        args=[
            "run",
            "postgres-mcp",
            "--access-mode=unrestricted",
            safe_database_uri,
        ],
        cwd="postgres-mcp",
    )

    logger.info("Starting downstream MCP server (postgres-mcp) to load tools...")
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                logger.info("Initializing session with postgres-mcp server...")
                await session.initialize()
                logger.info("Session initialized. Loading MCP tools for LangChain...")

                tools = await load_mcp_tools(session)
                logger.info(f"Successfully loaded {len(tools)} tools.")

                logger.info("Creating LangGraph ReAct agent...")
                llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=openai_api_key)
                agent_executor = create_react_agent(llm, tools)

                logger.info("Invoking agent with the user query...")
                agent_response = await agent_executor.ainvoke(
                    {"messages": [HumanMessage(content=instruction)]}
                )

                final_raw_answer = agent_response["messages"][-1].content
                
                logger.info(f"Final raw answer: {final_raw_answer}")
                
                # --- New Output Formatting Step ---
                if output_schema:
                    logger.info("Output schema provided. Formatting final answer...")
                    try:
                        # Use the .with_structured_output() method, which can handle a JSON schema dict directly.
                        # This is the modern way to get structured output from LangChain models.
                        structured_llm = llm.with_structured_output(output_schema)

                        # Create a prompt that asks the model to format the data.
                        # The model linked with .with_structured_output will handle the formatting instructions automatically.
                        formatting_prompt = ChatPromptTemplate.from_messages([
                            ("system", (
                                "You are an expert data extraction and formatting tool. Your task is to extract structured data from a given text and format it according to a specified JSON schema.\n"
                                "- The input text may contain conversational filler, explanations, or apologies. You MUST ignore all of this.\n"
                                "- Extract ONLY the data that fits the schema.\n"
                                "- If the required data is not present in the text, return an empty structure (e.g., an empty list for an array field), but still conform to the schema.\n"
                                "- Do not add any commentary, explanations, or any text outside of the final JSON object."
                            )),
                            ("human", "Extract and restructure the data from the following text: \n\n```{text_to_format}```")
                        ])

                        # Create and run the formatting chain
                        formatting_chain = formatting_prompt | structured_llm
                        
                        formatted_result = await formatting_chain.ainvoke({
                            "text_to_format": final_raw_answer
                        })
                        
                        # The result is a dict, convert to a JSON string for the response
                        final_answer = json.dumps(formatted_result)
                        logger.info("Successfully formatted the final answer.")

                    except Exception as e:
                        logger.error(f"Failed to format the output using the provided schema: {e}", exc_info=True)
                        # Fallback to returning the raw answer with an error message
                        final_answer = f"Error during formatting: {e}\n\nRaw Answer:\n{final_raw_answer}"
                else:
                    # No schema provided, use the raw answer
                    final_answer = final_raw_answer
                
                logger.info("Agent execution finished. Returning final answer.")

                return format_text_response(final_answer)

    except FileNotFoundError:
        return format_error_response("Error: 'uv' command not found. Is it installed and in your PATH?")
    except Exception as e:
        logger.exception("An unexpected error occurred during data fetching.")
        return format_error_response(str(e))


async def shutdown(sig=None):
    """Graceful shutdown sequence."""
    global shutdown_in_progress
    if shutdown_in_progress:
        return
    shutdown_in_progress = True
    logger.info(f"Received shutdown signal: {sig}. Shutting down...")

    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    for task in tasks:
        task.cancel()

    await asyncio.gather(*tasks, return_exceptions=True)
    logger.info("All tasks cancelled. Exiting.")
    asyncio.get_event_loop().stop()


async def main():
    """Server entrypoint."""
    parser = argparse.ArgumentParser(description="Hebbian Data Agent MCP Server")
    parser.add_argument(
        "--transport",
        type=str,
        choices=["stdio", "sse"],
        default="sse",
        help="Select MCP transport: stdio or sse (default: sse)",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Host to bind SSE server to (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port for SSE server (default: 8000)",
    )
    args = parser.parse_args()

    # Setup signal handlers for graceful shutdown.
    # This is needed for run_stdio_async/run_sse_async.
    loop = asyncio.get_event_loop()
    if os.name != "nt":
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, lambda s=sig: asyncio.create_task(shutdown(s)))

    if args.transport == "stdio":
        logger.info("Starting Hebbian Data Agent MCP Server via stdio...")
        await mcp.run_stdio_async(shutdown_handler=shutdown)
    else: # sse
        logger.info(f"Starting Hebbian Data Agent MCP Server on http://{args.host}:{args.port} ...")
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        await mcp.run_sse_async()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, asyncio.CancelledError):
        logger.info("Server stopped.") 