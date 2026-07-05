import os
import sys

# ABSOLUTE PATH ANCHOR: Forces Python to recognize the backend root directory for absolute imports
backend_root = os.path.dirname(os.path.abspath(__file__))
if backend_root not in sys.path:
    sys.path.insert(0, backend_root)

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import db
from init_db import SCHEMA_SQL
from rag.vector_store import vector_manager

# Import the new decoupled sub-router modules
from api.routers import repositories, scans

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("codesentinel.main")

@asynccontextmanager
async def app_lifespan(app: FastAPI):
    logger.info("Bootstrapping CodeSentinel application backend infrastructure components...")
    db.connect_postgres(settings.database_url)
    db.connect_mongodb(settings.MONGO_URI)
    vector_manager.initialize_vector_engine()

    logger.info("Verifying structural persistence tables layout state...")
    with db.pg_conn.cursor() as cursor:
        cursor.execute(SCHEMA_SQL)
    yield
    logger.info("Shutting down engine structures. Releasing client persistence bindings...")
    db.close_connections()

app = FastAPI(
    title="CodeSentinel Platform Backend Engine",
    description="Autonomous Codebase Intelligence & Architecture Governance Platform API Layer",
    version="1.0.0",
    lifespan=app_lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# HEALTH CHECK ENDPOINT - RETAINED EXACTLY AS REQUESTED
@app.get("/health", tags=["System Diagnostics"])
async def get_system_health():
    return {
        "status": "healthy",
        "environment": settings.ENV,
        "infrastructure": {
            "postgres": "connected" if db.pg_conn and not db.pg_conn.closed else "disconnected",
            "mongodb": "connected" if db.mongo_client else "disconnected"
        }
    }

# Mount sub-routers cleanly under the FastAPI tree
app.include_router(repositories.router)
app.include_router(scans.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app", 
        host="127.0.0.1", 
        port=settings.PORT, 
        reload=True,
        # ABSOLUTE FIX: Tells Uvicorn to completely ignore changes inside the cloned repos workspace
        reload_excludes=["cloned_repos/*", "**/cloned_repos/**"]
    )