# Hebbian Data Agent Demo

[![Status](https://img.shields.io/badge/status-active-success.svg)]()

> A demonstration of a new development paradigm where natural language instructions replace traditional API endpoints, allowing for more intuitive data-driven application development.

This repository contains two applications:
- **`dashboard_before`**: A standard web application built with a traditional REST API. Each feature requires a dedicated backend endpoint and frontend data-fetching logic.
- **`dashboard`**: An identical-looking application powered by the **Hebbian Data Agent**. It uses a single, universal backend endpoint that interprets natural language queries to fetch data, dramatically simplifying the codebase.

---

## Core Concept: From "How" to "What"

Programming has evolved from machine code to high-level languages, abstracting away the low-level "how" of computer operations. However, developers still manually "weave" code, defining the precise steps to achieve a goal. This project introduces the next step in this evolution: an architecture where developers simply **declare "what" they want in natural language**, and the agent figures out how to deliver it.

This moves beyond AI as a coding assistant (like Copilot) to AI as a core, dynamic component of the application's architecture.

---

## Before & After: The Real-World Impact

The difference is not in the UI, but in the developer experience.

### **Traditional Approach (`dashboard_before`)**

To add a new chart, a developer must:
1.  **Backend**: Write a new API endpoint with a hardcoded SQL query.
2.  **Frontend**: Write a new data-fetching hook tied to that specific endpoint.

**Backend (`dashboard_before/backend/main.py`)**
```python
@app.get("/api/deal-stages")
async def get_deal_stages():
    # ... database connection ...
    sql = "SELECT stage, COUNT(deal_id)::int AS count FROM deals GROUP BY stage;"
    # ... execute and return ...
```

**Frontend (`dashboard_before/frontend/src/hooks.ts`)**
```typescript
export function useDealStageCount(): FetchDataResponse<DealStageCount> {
  // ... boilerplate for fetching from "/api/deal-stages" ...
}
```

### **Hebbian Agent Approach (`dashboard`)**

To add a new chart, a developer simply:
1.  **Frontend**: Write a new natural language instruction for a reusable hook.

**Backend (`dashboard/backend/main.py`)**
```python
@app.post("/api/query")
async def post_query(request: QueryRequest):
    # Forwards the instruction to the agent
    data = await fetch_db(instruction=request.instruction, ...)
    return data
```

**Frontend (`dashboard/frontend/src/hooks.ts`)**
```typescript
export function useDealStageCount(): FetchDataResponse<DealStageCount> {
  return useDataFetcher<DealStageCount>(
    "Count the number of deals in each stage. Your final answer MUST be a single, valid JSON object..."
  );
}
```
The backend code never needs to change.

---

## Key Features

- **Natural Language to SQL**: Converts plain English instructions into executable SQL queries.
- **Intelligent JSON Output**: Infers the desired JSON structure from the instruction, with no predefined schema needed.
- **Dynamic & Universal API**: A single `/api/query` endpoint can serve virtually any data request.
- **Decoupled Architecture**: Frontend developers can create new data visualizations without requiring any backend changes.

---

## Architecture

```mermaid
graph TD
    subgraph "Hebbian-Powered Dashboard"
        A[React Frontend] -->|1. Natural Language Instruction| B(FastAPI Backend);
        B -->|2. Forward Instruction| C{Hebbian Data Agent};
        C -->|3. Generate & Execute SQL| D[(PostgreSQL DB)];
        D -->|4. Raw Data| C;
        C -->|5. Formatted JSON| B;
        B -->|6. JSON Response| A;
    end
```

---

## Getting Started

Follow these steps to run the demo application on your local machine.

### 1. Prerequisites

- [Python 3.9+](https://www.python.org/)
- [Node.js](https://nodejs.org/) (v18 or later recommended)
- [PostgreSQL](https://www.postgresql.org/)
- `uv` (recommended for Python environment): `pip install uv`

### 2. Environment Setup

1.  **Create a virtual environment:**
    ```bash
    uv venv
    source .venv/bin/activate
    ```

2.  **Set up environment variables:**
    Create a `.env` file in the project root by copying the example.
    ```bash
    cp .env.example .env
    ```
    Then, edit the `.env` file with your credentials:
    ```
    DATABASE_URI="postgresql://YOUR_USER:YOUR_PASSWORD@YOUR_HOST:5432/YOUR_DB"
    OPENAI_API_KEY="sk-..." # Your OpenAI API key
    FRONTEND_URL="http://localhost:5173"
    ```

### 3. Install Dependencies

- **Backend:**
  ```bash
  uv pip install -r dashboard/backend/requirements.txt
  ```
- **Frontend:**
  ```bash
  cd dashboard/frontend
  npm install
  cd ../..
  ```

### 4. Run the Application

You will need to run the backend and frontend servers in separate terminal windows.

- **Run the Hebbian agent:**
  ```bash
  uv run agent/main.py --host 127.0.0.1 --port 8000
  ```
- **Run the Backend Server:**
  ```bash
  cd dashboard/backend
  uv run fastapi dev --port 8001
  ```
- **Run the Frontend Server:**
  ```bash
  cd dashboard/frontend
  npm run dev
  ```

The application should now be available at `http://localhost:5173`.

---
