import uuid
import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import db

logger = logging.getLogger("codesentinel.api.repositories")
router = APIRouter(prefix="/api/v1/repositories", tags=["Repository Management"])

class RepositoryRegisterInput(BaseModel):
    repo_url: str
    default_branch: Optional[str] = "main"

@router.post("")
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