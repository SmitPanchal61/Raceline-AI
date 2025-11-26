"""
Build embeddings from race results and store in ChromaDB.
Run this script to populate the vector store for RAG queries.

Usage:
    python build_embeddings.py
"""

import psycopg
import os
from langchain_chroma import Chroma
from langchain_community.embeddings import OllamaEmbeddings
from langchain.schema import Document
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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


def fetch_race_data():
    """Fetch all race results from the database."""
    logger.info("Connecting to database...")
    conn = psycopg.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    query = """
        SELECT 
            races.grand_prix,
            races.race_date,
            races.circuit,
            drivers.driver_code,
            drivers.first_name || ' ' || drivers.last_name as driver_name,
            teams.team_name,
            results.position,
            results.points,
            results.fastest_lap,
            results.status
        FROM results
        JOIN drivers ON results.driver_id = drivers.id
        JOIN teams ON results.team_id = teams.id
        JOIN races ON results.race_id = races.id
        ORDER BY races.race_date, results.position
    """
    
    logger.info("Fetching race results...")
    cur.execute(query)
    rows = cur.fetchall()
    
    cur.close()
    conn.close()
    
    logger.info(f"Fetched {len(rows)} result records")
    return rows


def create_race_documents(race_data):
    """Convert race data into LangChain documents with rich context."""
    documents = []
    
    # Group by race
    races = {}
    for row in race_data:
        grand_prix = row[0]
        if grand_prix not in races:
            races[grand_prix] = {
                'date': row[1],
                'circuit': row[2],
                'results': []
            }
        races[grand_prix]['results'].append({
            'driver_code': row[3],
            'driver_name': row[4],
            'team': row[5],
            'position': row[6],
            'points': row[7],
            'fastest_lap': row[8],
            'status': row[9]
        })
    
    logger.info(f"Processing {len(races)} races...")
    
    # Create documents for each race
    for grand_prix, race_info in races.items():
        date = race_info['date'].strftime('%Y-%m-%d')
        circuit = race_info['circuit'] or 'Unknown'
        results = race_info['results']
        
        # Create overall race summary
        winner = results[0] if results else None
        if winner:
            fastest_lap_info = ""
            for r in results:
                if r['fastest_lap']:
                    fastest_lap_info = f" {r['driver_name']} set the fastest lap."
                    break
            
            summary = (
                f"The {grand_prix} took place on {date} at {circuit}. "
                f"{winner['driver_name']} ({winner['team']}) won the race in position 1, "
                f"earning {winner['points']} points.{fastest_lap_info}"
            )
            
            documents.append(Document(
                page_content=summary,
                metadata={
                    "source": f"{grand_prix} - Race Summary",
                    "race": grand_prix,
                    "date": date,
                    "type": "summary"
                }
            ))
        
        # Create detailed result documents (top 10)
        top_results = results[:10]
        result_text = f"Results for {grand_prix} ({date}):\n"
        for r in top_results:
            status = "" if r['status'] == 'Finished' else f" ({r['status']})"
            fastest = " - Fastest Lap" if r['fastest_lap'] else ""
            result_text += (
                f"P{r['position']}: {r['driver_name']} ({r['team']}) - "
                f"{r['points']} points{fastest}{status}\n"
            )
        
        documents.append(Document(
            page_content=result_text,
            metadata={
                "source": f"{grand_prix} - Full Results",
                "race": grand_prix,
                "date": date,
                "type": "detailed_results"
            }
        ))
        
        # Create driver-specific fact documents
        for r in results[:5]:  # Top 5 finishers
            driver_fact = (
                f"In the {grand_prix} ({date}), {r['driver_name']} "
                f"driving for {r['team']} finished in position {r['position']} "
                f"and scored {r['points']} points."
            )
            
            documents.append(Document(
                page_content=driver_fact,
                metadata={
                    "source": f"{grand_prix} - {r['driver_name']}",
                    "race": grand_prix,
                    "driver": r['driver_name'],
                    "date": date,
                    "type": "driver_result"
                }
            ))
    
    logger.info(f"Created {len(documents)} documents for embedding")
    return documents


def build_vector_store(documents):
    """Build and persist the vector store."""
    logger.info("Initializing Ollama embeddings...")
    embeddings = OllamaEmbeddings(
        base_url=OLLAMA_BASE_URL,
        model="nomic-embed-text"
    )
    
    logger.info("Creating vector store (this may take a few minutes)...")
    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        persist_directory=CHROMA_PERSIST_DIR
    )
    
    logger.info(f"Vector store created and persisted to {CHROMA_PERSIST_DIR}")
    return vectorstore


def main():
    """Main execution function."""
    try:
        logger.info("=" * 60)
        logger.info("RaceLine AI - Building RAG Vector Store")
        logger.info("=" * 60)
        
        # Step 1: Fetch data
        race_data = fetch_race_data()
        
        # Step 2: Create documents
        documents = create_race_documents(race_data)
        
        # Step 3: Build vector store
        vectorstore = build_vector_store(documents)
        
        # Step 4: Test retrieval
        logger.info("\nTesting vector store with sample query...")
        retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
        test_results = retriever.invoke("Who won the Bahrain Grand Prix?")
        
        logger.info(f"\nRetrieved {len(test_results)} documents:")
        for i, doc in enumerate(test_results, 1):
            logger.info(f"\n{i}. Source: {doc.metadata.get('source', 'Unknown')}")
            logger.info(f"   Content: {doc.page_content[:200]}...")
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ Vector store built successfully!")
        logger.info(f"📁 Location: {CHROMA_PERSIST_DIR}")
        logger.info(f"📊 Total documents: {len(documents)}")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"\n❌ Error building vector store: {e}")
        raise


if __name__ == "__main__":
    main()