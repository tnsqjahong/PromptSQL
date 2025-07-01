from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import json
from dotenv import load_dotenv
from typing import Dict, Any

# Clean import now that agent is installed as a package
from agent import fetch_db, AgentClientError

# Load environment variables - automatically searches current and parent directories
load_dotenv()

app = FastAPI()

# Configure CORS to allow requests from the React frontend
origins = [
    "http://localhost:5173",  # Default Vite dev server port
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 백엔드에서는 스키마를 하드코딩하지 않고, 프론트엔드에서 받은 스키마를 그대로 사용합니다.

# --- Pydantic model for the generic query endpoint ---
class QueryRequest(BaseModel):
    instruction: str
    output_schema: Dict[str, Any]


# 이제 모든 요청이 /api/query로 통합되므로 별도의 /api/deals 엔드포인트는 필요 없습니다.

@app.post("/api/query")
async def post_query(request: QueryRequest):
    """
    A generic API endpoint to query the data agent with any natural language instruction
    and receive structured data back based on the provided output schema.
    """
    db_uri = os.getenv("DATABASE_URI")
    if not db_uri:
        raise HTTPException(status_code=500, detail="DATABASE_URI environment variable not set.")

    try:
        # fetch_db가 내부적으로 캐싱과 최적화를 모두 처리
        data = await fetch_db(
            instruction=request.instruction,
            db_uri=db_uri,
            output_schema=request.output_schema
        )
        return data
    except AgentClientError as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch data from agent: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")
 