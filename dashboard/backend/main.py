import os
import json
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional

# Clean import now that agent is installed as a package
from agent.client import fetch_db, AgentClientError

# Load environment variables
load_dotenv()

app = FastAPI()

# Configure CORS to allow requests from the React frontend
origins = [os.getenv("FRONTEND_URL", "http://localhost:5173")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    instruction: str

@app.post("/api/query")
async def post_query(request: QueryRequest):
    """
    This endpoint is now a simple proxy to the agent.
    It trusts the agent's `fetch_db` function to return a clean,
    usable JSON object, and does no parsing or cleanup itself.
    """
    db_uri = os.getenv("DATABASE_URI")
    if not db_uri:
        raise HTTPException(status_code=500, detail="DATABASE_URI environment variable not set.")

    try:
        # We trust the agent library to handle all complexities.
        data = await fetch_db(
            instruction=request.instruction,
            db_uri=db_uri
        )
        # The data should already be a valid JSON object (dict/list)
        return data
    except AgentClientError as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch data from agent: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")
 