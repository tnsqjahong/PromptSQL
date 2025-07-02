import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import psycopg
from psycopg.rows import dict_row

app = FastAPI()

# Allow CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def get_db_connection():
    """Establishes a connection to the database that returns dicts."""
    db_uri = os.getenv("DATABASE_URI")
    if not db_uri:
        raise HTTPException(status_code=500, detail="DATABASE_URI environment variable not set.")
    try:
        conn = await psycopg.AsyncConnection.connect(db_uri, row_factory=dict_row)
        return conn
    except psycopg.OperationalError as e:
        raise HTTPException(status_code=503, detail=f"Could not connect to database: {e}")

# --- Traditional RESTful Endpoints ---
# Each endpoint is responsible for a single, specific piece of data.
# Adding a new chart on the frontend requires adding a new endpoint here.

@app.get("/api/deal-stages")
async def get_deal_stages():
    """Returns the count of deals per stage for the pie chart."""
    conn = await get_db_connection()
    try:
        async with conn.cursor() as cur:
            sql = "SELECT stage, COUNT(deal_id)::int AS count FROM deals GROUP BY stage ORDER BY stage;"
            await cur.execute(sql)
            results = await cur.fetchall()
            return {"stages": results}
    finally:
        await conn.close()

@app.get("/api/recent-deals")
async def get_recent_deals():
    """Returns the 5 most recent deals for the table."""
    conn = await get_db_connection()
    try:
        async with conn.cursor() as cur:
            sql = "SELECT deal_id, customer_name, stage FROM deals ORDER BY created_at DESC NULLS LAST LIMIT 5;"
            await cur.execute(sql)
            results = await cur.fetchall()
            return {"deals": results}
    finally:
        await conn.close()

@app.get("/api/monthly-sales")
async def get_monthly_sales():
    """Returns aggregated monthly sales for the last 6 months."""
    conn = await get_db_connection()
    try:
        async with conn.cursor() as cur:
            sql = """
                SELECT 
                    to_char(created_at, 'YYYY-MM') AS month,
                    SUM(deal_value)::float AS sales
                FROM deals
                WHERE created_at >= date_trunc('month', NOW() - interval '5 months')
                GROUP BY month
                ORDER BY month;
            """
            await cur.execute(sql)
            results = await cur.fetchall()
            return {"months": results}
    finally:
        await conn.close()

@app.get("/api/top-reps")
async def get_top_sales_reps():
    """Returns the top 5 sales reps by number of deals closed."""
    conn = await get_db_connection()
    try:
        async with conn.cursor() as cur:
            sql = """
                SELECT
                    o.name,
                    COUNT(d.deal_id)::int AS deals_count,
                    SUM(d.deal_value)::float AS total_value
                FROM deals d
                JOIN owners o ON d.owner_id = o.owner_id
                WHERE d.stage = 'Closed Won'
                GROUP BY o.name
                ORDER BY deals_count DESC
                LIMIT 5;
            """
            await cur.execute(sql)
            results = await cur.fetchall()
            return {"reps": results}
    finally:
        await conn.close()
 