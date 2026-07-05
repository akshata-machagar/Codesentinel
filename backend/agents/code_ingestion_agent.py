import logging
from tools.git.git_operations import git_cloner
from rag.code_chunker import code_indexer

logger = logging.getLogger("codesentinel.agents.ingestion")

class CodeIngestionAgentNode:
    def __init__(self):
        self.agent_name = "Agent 1: Code Ingestion Agent"

    def execute_ingestion_workflow(self, repo_url: str, repository_id: str, commit_sha: str = None) -> dict:
        """
        Orchestrates Step 1 Lifecycle:
        1. Clones codebase snapshot to local directory footprint.
        2. Generates structural chunk boundaries via tree-sitter AST queries.
        3. Computes locally cached embedding token vectors and updates ChromaDB.
        """
        logger.info(f"[{self.agent_name}] Commencing ingestion pass for {repo_url}...")
        
        try:
            # Step 1: Local repository download handling
            cloned_path = git_cloner.clone_repository(repo_url, commit_sha)
            
            # Step 2 & 3: Run the AST traversal pipeline and push vector blocks
            indexing_summary = code_indexer.process_and_index_directory(
                root_dir=cloned_path,
                repo_id=repository_id,
                commit_sha=commit_sha if commit_sha else "latest_head"
            )
            
            logger.info(f"[{self.agent_name}] Ingestion loop finished. Indexed: {indexing_summary['total_chunks_indexed']} blocks.")
            
            return {
                "agent": self.agent_name,
                "status": "completed",
                "cloned_directory": cloned_path,
                "vector_metrics": indexing_summary
            }
            
        except Exception as e:
            logger.error(f"[{self.agent_name}] Fatal breakdown during automated chunk ingest workflow: {str(e)}")
            return {
                "agent": self.agent_name,
                "status": "failed",
                "error": str(e)
            }

ingestion_agent_node = CodeIngestionAgentNode()