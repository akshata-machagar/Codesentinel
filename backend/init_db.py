import logging
from config import settings
from database import db

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("codesentinel.init_db")

SCHEMA_SQL = """
-- Enable UUID extension for high-performance indexing boundaries
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. REPOSITORIES SCHEMA
CREATE TABLE IF NOT EXISTS repositories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    repo_url VARCHAR(255) NOT NULL,
    default_branch VARCHAR(50) NOT NULL DEFAULT 'main',
    last_scanned_commit_sha VARCHAR(40),
    last_scanned_at TIMESTAMPTZ,
    scan_frequency VARCHAR(20) NOT NULL DEFAULT 'on_push'
);

-- 2. SCAN RUNS SCHEMA
CREATE TABLE IF NOT EXISTS scan_runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    repository_id UUID NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    commit_sha VARCHAR(40) NOT NULL,
    triggered_by VARCHAR(20) NOT NULL DEFAULT 'manual',
    status VARCHAR(20) NOT NULL DEFAULT 'running',
    overall_precision FLOAT DEFAULT 0.0,
    overall_recall FLOAT DEFAULT 0.0,
    critical_findings INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 3. SURFACED FINDINGS SCHEMA
CREATE TABLE IF NOT EXISTS findings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scan_run_id UUID NOT NULL REFERENCES scan_runs(id) ON DELETE CASCADE,
    agent_name VARCHAR(50) NOT NULL,
    finding_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    confidence_score FLOAT NOT NULL,
    evidence TEXT NOT NULL,
    correlated_finding_ids UUID[] DEFAULT '{}',
    golden_set_match BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 4. GOLDEN EVALUATION ISSUES SCHEMA
CREATE TABLE IF NOT EXISTS golden_issues (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    repository_id UUID REFERENCES repositories(id) ON DELETE CASCADE,
    issue_type VARCHAR(50) NOT NULL,
    expected_severity VARCHAR(20) NOT NULL,
    source VARCHAR(30) NOT NULL DEFAULT 'manually_seeded',
    cve_id VARCHAR(30),
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- 5. EVAL SCORE METRICS SCHEMA
CREATE TABLE IF NOT EXISTS eval_scores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scan_run_id UUID NOT NULL REFERENCES scan_runs(id) ON DELETE CASCADE,
    agent_name VARCHAR(50) NOT NULL,
    golden_issues_caught INTEGER NOT NULL DEFAULT 0,
    precision_score FLOAT NOT NULL DEFAULT 0.0,
    recall_score FLOAT NOT NULL DEFAULT 0.0,
    f1_score FLOAT NOT NULL DEFAULT 0.0,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
"""

def initialize_database_structures():
    logger.info("Connecting to target database cluster pipeline...")
    db.connect_postgres(settings.database_url)
    
    if not db.pg_conn:
        logger.error("Failed to establish a valid database session connection link.")
        return
        
    try:
        with db.pg_conn.cursor() as cursor:
            logger.info("Executing relational schema definitions...")
            cursor.execute(SCHEMA_SQL)
        logger.info("Schema tables successfully bound to the database instance.")
    except Exception as e:
        logger.error(f"Catastrophic schema table generation execution breakdown: {e}")
    finally:
        db.close_connections()

if __name__ == "__main__":
    initialize_database_structures()