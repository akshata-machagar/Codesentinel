import os
import sys
import logging
from langgraph.graph import StateGraph, START, END

# Force absolute import path mappings
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_root = os.path.dirname(current_dir)
if backend_root not in sys.path:
    sys.path.insert(0, backend_root)

from orchestration.state import ScanState
from tools.git.git_operations import git_cloner
from tools.code_analysis.dependency_resolver import dependency_resolver
from tools.security.owasp_patterns import security_pattern_matcher
from tools.security.llm_verifier import local_ai_verifier

logger = logging.getLogger("codesentinel.orchestration.graph")

def code_ingestion_node(state: ScanState) -> dict:
    """Node 1: Clones repository trees, reads source patterns, and maps package signatures."""
    logger.info(f"[Agent 1 Node] Commencing workspace extraction layer for ID: {state.repository_id}")
    try:
        cloned_path = git_cloner.clone_repository(state.repo_url, state.commit_sha)
        
        # 1. Map python files layout
        python_files = []
        for root, _, files in os.walk(cloned_path):
            for file in files:
                if file.endswith(".py"):
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, cloned_path)
                    python_files.append({"relative_path": rel_path, "full_path": full_path})
                    
        # 2. Extract out package declarations
        dependencies = dependency_resolver.parse_requirements(cloned_path)
        
        return {
            "cloned_directory": cloned_path,
            "parsed_files": python_files,
            "status": "ingested"
        }
    except Exception as e:
        logger.error(f"Ingestion worker node failure event logged: {str(e)}")
        return {"status": "failed", "error_message": str(e)}

def security_scanning_node(state: ScanState) -> dict:
    """Node 2: Runs regex check matchers with resilient AI Fallback."""
    logger.info(f"[Agent 2 Node] Commencing security scan...")
    
    collected_findings = []
    
    for file_meta in state.parsed_files:
        file_path = file_meta["full_path"]
        
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            
            regex_hits = security_pattern_matcher.analyze_source_code(content)
            
            for hit in regex_hits:
                # 1. Default to 'False Positive' if we can't confirm
                is_confirmed = True 
                
                # 2. Lazy Loading Logic
                if hit['severity'] in ['critical', 'high']:
                    try:
                        is_confirmed = local_ai_verifier.verify_vulnerability(hit["finding_type"], hit["evidence"])
                    except Exception as e:
                        logger.error(f"LLM Verification failed, defaulting to regex match: {e}")
                        is_confirmed = True # Keep the finding even if AI is offline
                
                # 3. Add to findings if confirmed
                if is_confirmed:
                    collected_findings.append({
                        "agent_name": "Agent 2: Security Scanning Agent",
                        "finding_type": hit["finding_type"],
                        "severity": hit["severity"],
                        "confidence_score": 95.0,
                        "evidence": f"File: {file_meta['relative_path']}: {hit['evidence']}",
                        "file_path": file_meta["relative_path"]
                    })
        except Exception as e:
            logger.error(f"Error scanning file {file_path}: {e}")
            
    return {"findings": collected_findings, "status": "completed"}


# Workflow construction remains unchanged
workflow = StateGraph(ScanState)
workflow.add_node("ingestion", code_ingestion_node)
workflow.add_node("security_scan", security_scanning_node)
workflow.add_edge(START, "ingestion")
workflow.add_edge("ingestion", "security_scan")
workflow.add_edge("security_scan", END)

scan_orchestrator = workflow.compile()