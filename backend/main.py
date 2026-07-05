from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import db

# Initialize a clean development logger output pattern
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("codesentinel.main")

@asynccontextmanager
async def app_lifespan(app: FastAPI):
    # Startup Events: Connect to database persistence nodes cleanly
    logger.info("Bootstrapping CodeSentinel application backend infrastructure components...")
    db.connect_postgres(settings.database_url)
    db.connect_mongodb(settings.MONGO_URI)
    yield
    # Shutdown Events: Disconnect cleanly
    logger.info("Shutting down engine structures. Releasing client persistence bindings...")
    db.close_connections()

app = FastAPI(
    title="CodeSentinel Platform Backend Engine",
    description="Autonomous Codebase Intelligence & Architecture Governance Platform API Layer [cite: 2]",
    version="1.0.0",
    lifespan=app_lifespan
)

# Apply open cross-origin allowances to smoothly accommodate our local Next.js environment communication needs later
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", tags=["System Diagnostics"])
async def get_system_health():
    return {
        "status": "healthy",
        "environment": settings.ENV,
        "infrastructure": {
            "postgres": "connected" if db.pg_conn and not db.pg_conn.closed else "disconnected",
            "mongodb": "connected" if db.mongo_client else "disconnected"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=settings.PORT, reload=True)