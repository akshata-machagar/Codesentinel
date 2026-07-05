import os
import sys
import logging
from langgraph.graph import StateGraph, START, END

# FORCE PATH RESILIENCE: Appends parent directory paths into the local runtime lookup canvas
current_dir = os.path.dirname(os.path.abspath(__file__)) # /backend/orchestration
backend_root = os.path.dirname(current_dir)             # /backend

if backend_root not in sys.path:
    sys.path.insert(0, backend_root)

from orchestration.state import ScanState
from tools.git.git_operations import git_cloner
from tools.code_analysis.parser_engine import code_parser

# Adaptive import to handle varying root layouts gracefully
try:
    from tools.security.owasp_patterns import security_pattern_matcher
except ModuleNotFoundError:
    # Fallback to absolute system context mapping if namespace structures shift
    sys.path.append(os.path.join(backend_root, "tools"))
    from security.owasp_patterns import security_pattern_matcher

logger = logging.getLogger("codesentinel.orchestration.graph")

# --- LEAVE ALL EXISITING NODE AND WORKFLOW LOGER CODE EXACTLY AS IT WAS BELOW THIS LINE ---
def code_ingestion_node(state: ScanState) -> dict:
    logger.info(f"[Graph Node] Starting repository ingestion pass for ID: {state.repository_id}")
    try:
        cloned_path = git_cloner.clone_repository(state.repo_url, state.commit_sha)
        
        python_files = []
        for root, _, files in os.walk(cloned_path):
            for file in files:
                if file.endswith(".py"):
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, cloned_path)
                    python_files.append({
                        "relative_path": rel_path,
                        "full_path": full_path
                    })
                    
        return {
            "cloned_directory": cloned_path,
            "parsed_files": python_files,
            "status": "ingested"
        }
    except Exception as e:
        logger.error(f"Ingestion Node crash: {str(e)}")
        return {"status": "failed", "error_message": str(e)}

def security_scanning_node(state: ScanState) -> dict:
    logger.info(f"[Graph Node] Starting security pattern-matching pass across codebase...")
    if state.status == "failed" or not state.cloned_directory:
        return {}
        
    collected_findings = []
    for file_meta in state.parsed_files:
        file_path = file_meta["full_path"]
        rel_path = file_meta["relative_path"]
        try:
            if os.path.exists(file_path):
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                
                regex_hits = security_pattern_matcher.analyze_source_code(content)
                for hit in regex_hits:
                    collected_findings.append({
                        "agent_name": "Agent 2: Security Scanning Agent",
                        "finding_type": hit["finding_type"],
                        "severity": hit["severity"],
                        "confidence_score": 85.0,
                        "evidence": f"File: {rel_path}\nLine {hit['line_number']}: {hit['evidence']}\nDescription: {hit['description']}",
                        "file_path": rel_path
                    })
        except Exception as file_err:
            logger.error(f"Failed to scan file {rel_path}: {file_err}")
            
    return {
        "findings": collected_findings,
        "status": "completed"
    }

workflow = StateGraph(ScanState)
workflow.add_node("ingestion", code_ingestion_node)
workflow.add_node("security_scan", security_scanning_node)

workflow.add_edge(START, "ingestion")
workflow.add_edge("ingestion", "security_scan")
workflow.add_edge("security_scan", END)

scan_orchestrator = workflow.compile()