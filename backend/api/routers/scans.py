import uuid
import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import db

logger = logging.getLogger("codesentinel.api.scans")
router = APIRouter(prefix="/api/v1/scans", tags=["Scan Lifecycle"])

class ScanTriggerInput(BaseModel):
    repository_id: str
    commit_sha: Optional[str] = "HEAD"

@router.post("/trigger")
async def trigger_dynamic_codebase_scan(payload: ScanTriggerInput):
    """Dynamically looks up a registered project identifier, clones its tree, and triggers Agent 1."""
    try:
        from agents.code_ingestion_agent import ingestion_agent_node
        
        with db.pg_conn.cursor() as cursor:
            cursor.execute(
                "SELECT repo_url, default_branch FROM repositories WHERE id = %s;",
                (payload.repository_id,)
            )
            repo_record = cursor.fetchone()
            
        if not repo_record:
            raise HTTPException(status_code=404, detail="Monitored repository signature not found.")
            
        repo_url, default_branch = repo_record
        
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

        agent_result = ingestion_agent_node.execute_ingestion_workflow(
            repo_url=repo_url,
            repository_id=payload.repository_id,
            commit_sha=payload.commit_sha
        )
        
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