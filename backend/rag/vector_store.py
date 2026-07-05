import logging
import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_community.embeddings import OllamaEmbeddings
from config import settings

logger = logging.getLogger("codesentinel.vector_store")

class VectorStoreManager:
    def __init__(self):
        self.client = None
        self.embeddings = None
        # Reference all 5 required system collections cleanly
        self.collections = {}

    def initialize_vector_engine(self):
        try:
            logger.info("Initializing local persistent ChromaDB vector storage engine...")
            
            # Configure ChromaDB to persist vector spaces directly into a local folder
            self.client = chromadb.PersistentClient(
                path="chroma_data",
                settings=ChromaSettings(allow_reset=True)
            )
            
            # Hook up our embedding pipelines to use the local Ollama daemon
            logger.info(f"Connecting embedding pipeline to local Ollama framework instance at {settings.OLLAMA_BASE_URL}...")
            self.embeddings = OllamaEmbeddings(
                base_url=settings.OLLAMA_BASE_URL,
                model="nomic-embed-text"
            )
            
            # Initialize our 5 explicit structural data collections
            collection_names = [
                "code_chunks", 
                "architecture_decisions", 
                "cve_knowledge", 
                "golden_set_examples", 
                "historical_findings"
            ]
            
            for name in collection_names:
                self.collections[name] = self.client.get_or_create_collection(name=name)
                
            logger.info("All 5 vector spaces successfully initialized and mapped.")
        except Exception as e:
            logger.error(f"Catastrophic failure initializing vector substrate engine: {e}")
            raise e

    def upsert_code_chunk(self, file_path: str, function_name: str, code_content: str, metadata: dict):
        """Helper method to convert code text into vectors and save it to ChromaDB."""
        try:
            # Generate the vector vector mapping representation from Ollama
            vector_embedding = self.embeddings.embed_query(code_content)
            
            # Create a deterministic primary key anchor identifier string
            chunk_id = f"{file_path}::{function_name}"
            
            # Inject payload elements securely into the code storage collection space
            self.collections["code_chunks"].upsert(
                ids=[chunk_id],
                embeddings=[vector_embedding],
                documents=[code_content],
                metadatas=[metadata]
            )
        except Exception as e:
            logger.error(f"Failed to index code chunk semantic data block: {e}")

vector_manager = VectorStoreManager()