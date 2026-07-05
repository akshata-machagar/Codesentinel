from contextlib import asynccontextmanager
import logging
import os
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from config import settings
from database import db
from init_db import SCHEMA_SQL
from rag.vector_store import vector_manager

# Initialize a clean development logger output pattern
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

# --- DYNAMIC API DATA STRUCTS (SCHEMAS) ---
class RepositoryRegisterInput(BaseModel):
    repo_url: str
    default_branch: Optional[str] = "main"

class ScanTriggerInput(BaseModel):
    repository_id: str
    commit_sha: Optional[str] = "HEAD"


# --- SYSTEM DIAGNOSTICS ENDPOINTS ---

@app.get("/health", tags=["System Diagnostics"])
async def get_system_health():
    """Returns database connection states safely without disruption."""
    return {
        "status": "healthy",
        "environment": settings.ENV,
        "infrastructure": {
            "postgres": "connected" if db.pg_conn and not db.pg_conn.closed else "disconnected",
            "mongodb": "connected" if db.mongo_client else "disconnected"
        }
    }


# --- REPOSITORY & SCAN LIFECYCLE MANAGEMENT ---

@app.post("/api/v1/repositories", tags=["Repository Management"])
async def register_new_repository(payload: RepositoryRegisterInput):
    """Registers a codebase inside PostgreSQL to track continuous governance scans."""
    try:
        repo_id = str(uuid.uuid4())
        with db.pg_conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO repositories (id, repo_url, default_branch, last_scanned_at)
                VALUES (%s, %s, %s, NOW())
                RETURNING id, repo_url, default_branch;
                """,
                (repo_id, payload.repo_url, payload.default_branch)
            )
            db.pg_conn.commit()
            record = cursor.fetchone()
            
        return {
            "status": "success",
            "message": "Repository successfully registered under system governance.",
            "repository": {
                "id": record[0],
                "repo_url": record[1],
                "default_branch": record[2]
            }
        }
    except Exception as e:
        db.pg_conn.rollback()
        raise HTTPException(status_code=500, detail=f"Database insertion error: {str(e)}")


@app.post("/api/v1/scans/trigger", tags=["Scan Lifecycle"])
async def trigger_dynamic_codebase_scan(payload: ScanTriggerInput):
    """Dynamically looks up a registered project identifier, clones its tree, and triggers Agent 1."""
    try:
        from agents.code_ingestion_agent import ingestion_agent_node
        
        # 1. Retrieve repo configs from PostgreSQL
        with db.pg_conn.cursor() as cursor:
            cursor.execute(
                "SELECT repo_url, default_branch FROM repositories WHERE id = %s;",
                (payload.repository_id,)
            )
            repo_record = cursor.fetchone()
            
        if not repo_record:
            raise HTTPException(status_code=404, detail="Monitored repository signature not found.")
            
        repo_url, default_branch = repo_record
        
        # 2. Open tracking row inside PostgreSQL
        scan_id = str(uuid.uuid4())
        with db.pg_conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO scan_runs (id, repository_id, commit_sha, triggered_by, status)
                VALUES (%s, %s, %s, 'manual', 'running');
                """,
                (scan_id, payload.repository_id, payload.commit_sha)
            )
            db.pg_conn.commit()

        # 3. Hand control to Agent 1 for parsing and embedding processing
        agent_result = ingestion_agent_node.execute_ingestion_workflow(
            repo_url=repo_url,
            repository_id=payload.repository_id,
            commit_sha=payload.commit_sha
        )
        
        # 4. Finalize database run metrics
        status_flag = "completed" if agent_result["status"] == "completed" else "failed"
        with db.pg_conn.cursor() as cursor:
            cursor.execute(
                "UPDATE scan_runs SET status = %s WHERE id = %s;",
                (status_flag, scan_id)
            )
            db.pg_conn.commit()

        if agent_result["status"] == "failed":
            raise HTTPException(status_code=500, detail=agent_result["error"])

        return {
            "message": "Dynamic Automated Scan successfully completed.",
            "scan_run_id": scan_id,
            "pipeline_summary": agent_result
        }
        
    except Exception as e:
        if 'scan_id' in locals():
            with db.pg_conn.cursor() as cursor:
                cursor.execute("UPDATE scan_runs SET status = 'failed' WHERE id = %s;", (scan_id,))
                db.pg_conn.commit()
        raise HTTPException(status_code=500, detail=f"Dynamic scan failure: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=settings.PORT, reload=True)