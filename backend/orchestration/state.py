from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ScanState(BaseModel):
    """The unified data surface moving across CodeSentinel agent reasoning nodes."""
    repository_id: str
    scan_run_id: str
    repo_url: str
    commit_sha: str
    cloned_directory: Optional[str] = None
    
    # Shared data storage arrays accessible by analysis agents
    parsed_files: List[Dict[str, Any]] = Field(default_factory=list)
    findings: List[Dict[str, Any]] = Field(default_factory=list)
    
    # State flags tracking workflow progress
    status: str = "initialized"
    error_message: Optional[str] = None