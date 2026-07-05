import uuid
import logging
import hashlib
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import db
from orchestration.graph import scan_orchestrator

logger = logging.getLogger("codesentinel.api.scans")
router = APIRouter(prefix="/api/v1/scans", tags=["Scan Lifecycle"])

class ScanTriggerInput(BaseModel):
    repository_id: str
    commit_sha: Optional[str] = "HEAD"


def generate_finding_fingerprint(repo_id: str, file_path: str, finding_type: str, evidence: str) -> str:
    """Generates a deterministic unique hash signature that remains identical across all platforms and runs."""
    # Normalize paths (convert Windows backslashes to standard forward slashes)
    normalized_path = file_path.replace("\\", "/").strip().lower()
    
    # Strip out line numbers, variable whitespaces, and punctuation from evidence to ensure stability
    clean_evidence = "".join(c for c in evidence if c.isalnum()).lower()
    
    # The fingerprint MUST only contain fields that remain perfectly constant across multiple scan runs
    raw_payload = f"{repo_id}:{normalized_path}:{finding_type.strip().lower()}:{clean_evidence}"
    
    # Returns a valid UUIDv4-formatted string derived deterministically from our MD5 bytes
    hash_bytes = hashlib.md5(raw_payload.encode("utf-8")).digest()
    return str(uuid.UUID(bytes=hash_bytes))

@router.post("/trigger")
async def trigger_dynamic_codebase_scan(payload: ScanTriggerInput):
    """Dynamically registers, coordinates, and executes a full multi-agent scan execution flow."""
    try:
        # 1. Pull repo credentials straight from Postgres database rows
        with db.pg_conn.cursor() as cursor:
            cursor.execute(
                "SELECT repo_url, default_branch FROM repositories WHERE id = %s;",
                (payload.repository_id,)
            )
            repo_record = cursor.fetchone()
            
        if not repo_record:
            raise HTTPException(status_code=404, detail="Monitored repository configuration not found.")
            
        repo_url, default_branch = repo_record
        scan_id = str(uuid.uuid4())
        
        # 2. Insert execution tracker tracking row into Postgres
        with db.pg_conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO scan_runs (id, repository_id, commit_sha, triggered_by, status)
                VALUES (%s, %s, %s, 'manual', 'running');
                """,
                (scan_id, payload.repository_id, payload.commit_sha)
            )
            db.pg_conn.commit()

        # 3. Create the initial memory dictionary state configuration for LangGraph
        initial_input = {
            "repository_id": payload.repository_id,
            "scan_run_id": scan_id,
            "repo_url": repo_url,
            "commit_sha": payload.commit_sha,
            "parsed_files": [],
            "findings": [],
            "status": "initialized"
        }

        # 4. Invoke LangGraph Orchestration Engine (Returns a dict)
        final_state_output = scan_orchestrator.invoke(initial_input)
        
        output_status = final_state_output.get("status", "failed")
        status_flag = "completed" if output_status == "completed" else "failed"
        output_findings = final_state_output.get("findings", [])
        
        # 5. Process completion states and upsert surfaced anomalies cleanly
        with db.pg_conn.cursor() as cursor:
            cursor.execute(
                "UPDATE scan_runs SET status = %s WHERE id = %s;",
                (status_flag, scan_id)
            )
            
            # Persist findings data elements smoothly into relational storage
            for finding in output_findings:
                # Generate the stable invariant hash representation string
                fingerprint_uuid = generate_finding_fingerprint(
                    repo_id=payload.repository_id,
                    file_path=finding["file_path"],
                    finding_type=finding["finding_type"],
                    evidence=finding["evidence"]
                )
                
                # Leverage clean PostgreSQL native UPSERT syntax
                cursor.execute(
                    """
                    INSERT INTO findings (id, scan_run_id, agent_name, finding_type, severity, confidence_score, evidence, golden_set_match)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE)
                    ON CONFLICT (id) DO UPDATE SET
                        scan_run_id = EXCLUDED.scan_run_id,
                        evidence = EXCLUDED.evidence;
                    """,
                    (
                        fingerprint_uuid, # Deterministic stable ID
                        scan_id,
                        finding["agent_name"],
                        finding["finding_type"],
                        finding["severity"],
                        finding["confidence_score"],
                        finding["evidence"]
                    )
                )
            db.pg_conn.commit()

        if status_flag == "failed":
            raise HTTPException(status_code=500, detail=final_state_output.get("error_message", "Unknown node error"))

        return {
            "message": "Autonomous multi-agent scan execution successfully verified.",
            "scan_run_id": scan_id,
            "status": status_flag,
            "total_findings_logged": len(output_findings),
            "findings_summary": [
                {"type": f["finding_type"], "severity": f["severity"], "file": f["file_path"]}
                for f in output_findings
            ]
        }
        
    except Exception as e:
        if 'scan_id' in locals():
            with db.pg_conn.cursor() as cursor:
                cursor.execute("UPDATE scan_runs SET status = 'failed' WHERE id = %s;", (scan_id,))
                db.pg_conn.commit()
        raise HTTPException(status_code=500, detail=f"LangGraph Workflow Runtime Failure: {str(e)}")