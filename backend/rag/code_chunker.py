import os
import logging
from tools.code_analysis.parser_engine import code_parser
from rag.vector_store import vector_manager

logger = logging.getLogger("codesentinel.code_chunker")

class CodebaseChunkerIndexer:
    def __init__(self):
        # Tracking field mapped to the target collection name
        self.collection_name = "code_chunks"

    def process_and_index_directory(self, root_dir: str, repo_id: str, commit_sha: str) -> dict:
        """
        Walks a directory, extracts python functions via AST parsing,
        and indexes them directly using the existing vector_manager interface.
        """
        logger.info(f"Scanning directory {root_dir} for structural codebase chunking...")
        
        chunks_indexed = 0
        skipped_files = 0

        for root, _, files in os.walk(root_dir):
            for file in files:
                if file.endswith(".py"):
                    file_path = os.path.join(root, file)
                    relative_path = os.path.relpath(file_path, root_dir)
                    
                    try:
                        # Extract the AST structural blocks from our language parser engine
                        ast_findings = code_parser.parse_source_file(file_path)
                        
                        if "error" in ast_findings:
                            continue

                        functions = ast_findings.get("functions", [])
                        if not functions:
                            continue

                        for func in functions:
                            # Contextual wrapper formatting to maintain function visibility scope
                            chunk_text = (
                                f"File: {relative_path}\n"
                                f"Function: {func['name']}\n"
                                f"Lines: {func['start_line']}-{func['end_line']}\n"
                                f"Source Code:\n{func['body']}"
                            )
                            
                            metadata = {
                                "repository_id": str(repo_id),
                                "commit_sha": str(commit_sha),
                                "file_path": relative_path,
                                "function_name": func["name"],
                                "start_line": func["start_line"],
                                "end_line": func["end_line"],
                                "chunk_type": "function_level"
                            }
                            
                            # MAPS DIRECTLY TO YOUR EXISTING SIGNATURE:
                            # upsert_code_chunk(file_path, function_name, code_content, metadata)
                            vector_manager.upsert_code_chunk(
                                file_path=relative_path,
                                function_name=func["name"],
                                code_content=chunk_text,
                                metadata=metadata
                            )
                            chunks_indexed += 1

                    except Exception as e:
                        logger.error(f"Failed to process and index code chunks for file {relative_path}: {str(e)}")
                        skipped_files += 1

        return {
            "status": "success",
            "total_chunks_indexed": chunks_indexed,
            "skipped_files_count": skipped_files
        }

code_indexer = CodebaseChunkerIndexer()