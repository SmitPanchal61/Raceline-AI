from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import psycopg
from contextlib import contextmanager
import os
from datetime import datetime
import logging
import subprocess

# RAG imports
from langchain_community.llms import Ollama
from langchain_chroma import Chroma
from langchain_community.embeddings import OllamaEmbeddings
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from fastf1_service import fastf1_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="RaceLine AI API", version="1.0.0")

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database Configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "raceline_db"),
    "user": os.getenv("DB_USER", "raceline_user"),
    "password": os.getenv("DB_PASSWORD", "raceline_pass"),
}

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./vectordb")

# Database connection pool
@contextmanager
def get_db_connection():
    conn = psycopg.connect(**DB_CONFIG)
    try:
        yield conn
    finally:
        conn.close()

# Pydantic Models
class ResultResponse(BaseModel):
    id: int
    driver_code: str
    driver_name: str
    team_name: str
    grand_prix: str
    race_date: str
    position: int
    points: float
    fastest_lap: bool

class PaginatedResults(BaseModel):
    results: List[ResultResponse]
    total: int
    page: int
    limit: int
    total_pages: int

class Driver(BaseModel):
    id: int
    driver_code: str
    first_name: str
    last_name: str
    nationality: str

class Team(BaseModel):
    id: int
    team_name: str

class Race(BaseModel):
    id: int
    grand_prix: str
    race_date: str
    circuit: Optional[str]

class AIResponse(BaseModel):
    query: str
    answer: str
    sources: Optional[List[str]] = None

class StandingEntry(BaseModel):
    position: int
    driver_code: Optional[str] = None
    driver_first_name: Optional[str] = None
    driver_last_name: Optional[str] = None
    team_name: str
    points: float
    wins: int

class Season(BaseModel):
    year: int

# Initialize LLM and Embeddings (lazy loading)
_llm = None
_embeddings = None
_vectorstore = None

def get_llm():
    global _llm
    if _llm is None:
        try:
            _llm = Ollama(
                base_url=OLLAMA_BASE_URL,
                model="llama3.2",
                temperature=0.7
            )
            logger.info("LLM initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {e}")
            raise HTTPException(status_code=503, detail="LLM service unavailable")
    return _llm

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        try:
            _embeddings = OllamaEmbeddings(
                base_url=OLLAMA_BASE_URL,
                model="nomic-embed-text"
            )
            logger.info("Embeddings initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize embeddings: {e}")
            raise HTTPException(status_code=503, detail="Embeddings service unavailable")
    return _embeddings

def get_vectorstore():
    global _vectorstore
    if _vectorstore is None:
        try:
            embeddings = get_embeddings()
            _vectorstore = Chroma(
                persist_directory=CHROMA_PERSIST_DIR,
                embedding_function=embeddings
            )
            logger.info("Vector store loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load vector store: {e}")
            raise HTTPException(status_code=503, detail="Vector store unavailable. Run build_embeddings.py first.")
    return _vectorstore

# Health Check
@app.get("/healthz")
async def health_check():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Database unavailable")

# Get All Drivers
@app.get("/drivers", response_model=List[Driver])
async def get_drivers():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT id, driver_code, first_name, last_name, nationality
                    FROM drivers
                    ORDER BY last_name
                """)
                rows = cur.fetchall()
                return [
                    Driver(
                        id=row[0],
                        driver_code=row[1],
                        first_name=row[2],
                        last_name=row[3],
                        nationality=row[4]
                    )
                    for row in rows
                ]
    except Exception as e:
        logger.error(f"Error fetching drivers: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Get All Teams
@app.get("/teams", response_model=List[Team])
async def get_teams():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, team_name FROM teams ORDER BY team_name")
                rows = cur.fetchall()
                return [Team(id=row[0], team_name=row[1]) for row in rows]
    except Exception as e:
        logger.error(f"Error fetching teams: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Get All Races
@app.get("/races", response_model=List[Race])
async def get_races():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT id, grand_prix, race_date, circuit
                    FROM races
                    ORDER BY race_date DESC
                """)
                rows = cur.fetchall()
                return [
                    Race(
                        id=row[0],
                        grand_prix=row[1],
                        race_date=row[2].isoformat(),
                        circuit=row[3]
                    )
                    for row in rows
                ]
    except Exception as e:
        logger.error(f"Error fetching races: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Get Available Seasons
@app.get("/seasons", response_model=List[Season])
async def get_seasons():
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT DISTINCT season 
                    FROM races 
                    ORDER BY season DESC
                """)
                rows = cur.fetchall()
                return [Season(year=row[0]) for row in rows]
    except Exception as e:
        logger.error(f"Error fetching seasons: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Sync Season Data from FastF1
@app.post("/admin/sync-season/{season}")
async def sync_season(season: int):
    try:
        if season < 2018 or season > 2025:
            raise HTTPException(
                status_code=400, 
                detail="Season must be between 2018 and 2025"
            )
        
        # Run sync in background (simplified version)
        import subprocess
        result = subprocess.run(
            ["python", "sync_season.py", str(season)],
            capture_output=True,
            text=True,
            timeout=600  # 10 minute timeout
        )
        
        if result.returncode == 0:
            return {
                "status": "success",
                "season": season,
                "message": f"Season {season} synced successfully",
                "output": result.stdout
            }
        else:
            return {
                "status": "error",
                "season": season,
                "message": "Sync failed",
                "error": result.stderr
            }
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Sync timeout - season too large")
    except Exception as e:
        logger.error(f"Sync error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Get Driver Standings
@app.get("/standings/drivers", response_model=List[StandingEntry])
async def get_driver_standings(season: int = Query(..., ge=2018, le=2025)):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Calculate standings from results
                cur.execute("""
                    SELECT 
                        d.driver_code,
                        d.first_name,
                        d.last_name,
                        t.team_name,
                        SUM(r.points) as total_points,
                        COUNT(CASE WHEN r.position = 1 THEN 1 END) as wins
                    FROM results r
                    JOIN drivers d ON r.driver_id = d.id
                    JOIN teams t ON r.team_id = t.id
                    JOIN races ra ON r.race_id = ra.id
                    WHERE ra.season = %s
                    GROUP BY d.driver_code, d.first_name, d.last_name, t.team_name
                    ORDER BY total_points DESC, wins DESC
                """, (season,))
                
                rows = cur.fetchall()
                standings = []
                for idx, row in enumerate(rows, 1):
                    standings.append(StandingEntry(
                        position=idx,
                        driver_code=row[0],
                        driver_first_name=row[1],
                        driver_last_name=row[2],
                        team_name=row[3],
                        points=float(row[4]),
                        wins=row[5]
                    ))
                return standings
    except Exception as e:
        logger.error(f"Error fetching driver standings: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Get Constructor Standings
@app.get("/standings/constructors", response_model=List[StandingEntry])
async def get_constructor_standings(season: int = Query(..., ge=2018, le=2025)):
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        t.team_name,
                        SUM(r.points) as total_points,
                        COUNT(CASE WHEN r.position = 1 THEN 1 END) as wins
                    FROM results r
                    JOIN teams t ON r.team_id = t.id
                    JOIN races ra ON r.race_id = ra.id
                    WHERE ra.season = %s
                    GROUP BY t.team_name
                    ORDER BY total_points DESC, wins DESC
                """, (season,))
                
                rows = cur.fetchall()
                standings = []
                for idx, row in enumerate(rows, 1):
                    standings.append(StandingEntry(
                        position=idx,
                        team_name=row[0],
                        points=float(row[1]),
                        wins=row[2]
                    ))
                return standings
    except Exception as e:
        logger.error(f"Error fetching constructor standings: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Get Results with Filters, Pagination, Sorting
@app.get("/results", response_model=PaginatedResults)
async def get_results(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort: Optional[str] = Query("race_date", regex="^(race_date|position|points)$"),
    order: Optional[str] = Query("desc", regex="^(asc|desc)$"),
    grand_prix: Optional[str] = None,
    driver_code: Optional[str] = None,
):
    try:
        offset = (page - 1) * limit
        
        # Build query with filters
        where_clauses = []
        params = []
        
        if grand_prix:
            where_clauses.append("races.grand_prix ILIKE %s")
            params.append(f"%{grand_prix}%")
        
        if driver_code:
            where_clauses.append("drivers.driver_code = %s")
            params.append(driver_code)
        
        where_sql = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
        
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Get total count
                count_query = f"""
                    SELECT COUNT(*)
                    FROM results
                    JOIN drivers ON results.driver_id = drivers.id
                    JOIN teams ON results.team_id = teams.id
                    JOIN races ON results.race_id = races.id
                    {where_sql}
                """
                cur.execute(count_query, params)
                total = cur.fetchone()[0]
                
                # Get paginated results
                data_query = f"""
                    SELECT 
                        results.id,
                        drivers.driver_code,
                        drivers.first_name || ' ' || drivers.last_name as driver_name,
                        teams.team_name,
                        races.grand_prix,
                        races.race_date,
                        results.position,
                        results.points,
                        results.fastest_lap
                    FROM results
                    JOIN drivers ON results.driver_id = drivers.id
                    JOIN teams ON results.team_id = teams.id
                    JOIN races ON results.race_id = races.id
                    {where_sql}
                    ORDER BY {sort} {order.upper()}
                    LIMIT %s OFFSET %s
                """
                cur.execute(data_query, params + [limit, offset])
                rows = cur.fetchall()
                
                results = [
                    ResultResponse(
                        id=row[0],
                        driver_code=row[1],
                        driver_name=row[2],
                        team_name=row[3],
                        grand_prix=row[4],
                        race_date=row[5].isoformat(),
                        position=row[6],
                        points=float(row[7]),
                        fastest_lap=row[8]
                    )
                    for row in rows
                ]
                
                total_pages = (total + limit - 1) // limit
                
                return PaginatedResults(
                    results=results,
                    total=total,
                    page=page,
                    limit=limit,
                    total_pages=total_pages
                )
    except Exception as e:
        logger.error(f"Error fetching results: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# AI Chat Endpoint (No RAG)
@app.get("/ai/ask", response_model=AIResponse)
async def ai_ask(query: str = Query(..., min_length=1)):
    try:
        llm = get_llm()
        
        prompt = f"""You are an AI assistant for Formula 1 racing analytics. 
Answer the following question concisely and accurately:

Question: {query}

Answer:"""
        
        response = llm.invoke(prompt)
        
        return AIResponse(query=query, answer=response, sources=None)
    except Exception as e:
        logger.error(f"AI chat error: {e}")
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

# RAG Q&A Endpoint
@app.get("/rag/ask", response_model=AIResponse)
async def rag_ask(query: str = Query(..., min_length=1)):
    try:
        llm = get_llm()
        vectorstore = get_vectorstore()
        
        # Custom prompt for grounded answers
        prompt_template = """Use the following pieces of context to answer the question at the end. 
If you don't know the answer based on the context, just say that you don't have enough information.
Always cite which race or driver the information comes from.

Context:
{context}

Question: {question}

Answer:"""
        
        PROMPT = PromptTemplate(
            template=prompt_template,
            input_variables=["context", "question"]
        )
        
        # Create retrieval chain
        qa_chain = RetrievalQA.from_chain_type(
            llm=llm,
            chain_type="stuff",
            retriever=vectorstore.as_retriever(search_kwargs={"k": 6}),
            chain_type_kwargs={"prompt": PROMPT},
            return_source_documents=True
        )
        
        result = qa_chain.invoke({"query": query})
        
        # Extract sources
        sources = []
        if "source_documents" in result:
            for doc in result["source_documents"]:
                if "source" in doc.metadata:
                    sources.append(doc.metadata["source"])
        
        return AIResponse(
            query=query,
            answer=result["result"],
            sources=sources[:3] if sources else None
        )
    except Exception as e:
        logger.error(f"RAG error: {e}")
        raise HTTPException(status_code=500, detail=f"RAG service error: {str(e)}")

# Admin: Reindex embeddings
@app.post("/admin/reindex")
async def reindex_embeddings():
    try:
        # This would typically call build_embeddings.py
        return {"status": "success", "message": "Run build_embeddings.py to reindex"}
    except Exception as e:
        logger.error(f"Reindex error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)