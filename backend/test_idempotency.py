# backend/test_idempotency.py
import os
import sys
import uuid
import logging

# Ensure absolute import path mapping matches backend layout
backend_root = os.path.dirname(os.path.abspath(__file__))
if backend_root not in sys.path:
    sys.path.insert(0, backend_root)

from database import db
from config import settings
from api.routers.scans import generate_finding_fingerprint

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("codesentinel.test")

def print_table_state(cursor, phase_title):
    """Utility helper to print out the current state of stored findings."""
    cursor.execute("SELECT id, scan_run_id, finding_type, severity FROM findings;")
    records = cursor.fetchall()
    logger.info(f"\n===== 📊 TABLE STATE AFTER: {phase_title} =====")
    logger.info(f"Total rows currently on disk: {len(records)}")
    for row in records:
        logger.info(f" -> ID: {row[0][:8]}... | Scan Run ID: {row[1][:8]}... | Type: {row[2]:<18} | Severity: {row[3]}")
    logger.info("==================================================\n")

def run_simulation():
    db.connect_postgres(settings.database_url)
    
    with db.pg_conn.cursor() as cursor:
        # DYNAMIC LOOKUP: Grab the real repository ID that you registered earlier!
        cursor.execute("SELECT id FROM repositories LIMIT 1;")
        repo_record = cursor.fetchone()
        
        if not repo_record:
            logger.error("❌ No registered repositories found in PostgreSQL! Please register one first via the API.")
            db.close_connections()
            return
            
        real_repo_id = repo_record[0]
        logger.info(f"🔗 Found active repository constraint anchor. Using ID: {real_repo_id}")

        # Clear out previous remnants to isolate our test run variables clean
        cursor.execute("TRUNCATE TABLE findings CASCADE;")
        # Clean up our scan tracker runs for this specific repository context
        cursor.execute("DELETE FROM scan_runs WHERE repository_id = %s;", (real_repo_id,))
        db.pg_conn.commit()
        logger.info("🧼 Cleaned findings and scan workspaces. Commencing simulation lifecycle rules...")

        # =====================================================================
        # PASS 1: SCAN 1 (RUN ALPHA) - Developer introduces 2 initial issues
        # =====================================================================
        scan_run_alpha = str(uuid.uuid4()) 
        findings_scan_1 = [
            {
                "file_path": "backend\\vulnerable_canary.py",
                "finding_type": "sql_injection",
                "severity": "critical",
                "evidence": "cursor.execute(f'SELECT * FROM accounts WHERE username = ...')"
            },
            {
                "file_path": "backend\\vulnerable_canary.py",
                "finding_type": "hardcoded_secrets",
                "severity": "high",
                "evidence": "aws_secret_token = 'AKIAIOSFODNN7EXAMPLE_SECRET_KEY_STRING'"
            }
        ]

        logger.info(f"▶️ [SCAN 1] Commencing Scan Run Alpha ({scan_run_alpha})")
        
        # Insert parent scan run securely under our real repository relation
        cursor.execute(
            """
            INSERT INTO scan_runs (id, repository_id, commit_sha, triggered_by, status)
            VALUES (%s, %s, 'HEAD', 'manual', 'completed');
            """,
            (scan_run_alpha, real_repo_id)
        )

        for item in findings_scan_1:
            fingerprint = generate_finding_fingerprint(real_repo_id, item["file_path"], item["finding_type"], item["evidence"])
            cursor.execute(
                """
                INSERT INTO findings (id, scan_run_id, agent_name, finding_type, severity, confidence_score, evidence, golden_set_match)
                VALUES (%s, %s, 'Agent 2: Security Scanning Agent', %s, %s, 85, %s, FALSE)
                ON CONFLICT (id) DO UPDATE SET scan_run_id = EXCLUDED.scan_run_id;
                """,
                (fingerprint, scan_run_alpha, item["finding_type"], item["severity"], item["evidence"])
            )
        db.pg_conn.commit()
        print_table_state(cursor, "SCAN 1 (RUN ALPHA)")

        # =====================================================================
        # PASS 2: SCAN 2 (RUN BETA) - Re-scanned with zero fixes implemented
        # =====================================================================
        scan_run_beta = str(uuid.uuid4())
        logger.info(f"▶️ [SCAN 2] Commencing Scan Run Beta ({scan_run_beta}) - No Code Changes")
        
        cursor.execute(
            """
            INSERT INTO scan_runs (id, repository_id, commit_sha, triggered_by, status)
            VALUES (%s, %s, 'HEAD', 'manual', 'completed');
            """,
            (scan_run_beta, real_repo_id)
        )
        
        for item in findings_scan_1:
            fingerprint = generate_finding_fingerprint(real_repo_id, item["file_path"], item["finding_type"], item["evidence"])
            cursor.execute(
                """
                INSERT INTO findings (id, scan_run_id, agent_name, finding_type, severity, confidence_score, evidence, golden_set_match)
                VALUES (%s, %s, 'Agent 2: Security Scanning Agent', %s, %s, 85, %s, FALSE)
                ON CONFLICT (id) DO UPDATE SET scan_run_id = EXCLUDED.scan_run_id;
                """,
                (fingerprint, scan_run_beta, item["finding_type"], item["severity"], item["evidence"])
            )
        db.pg_conn.commit()
        print_table_state(cursor, "SCAN 2 (RUN BETA)")

        # =====================================================================
        # PASS 3: SCAN 3 (RUN GAMMA) - Developer appends a 3rd new issue
        # =====================================================================
        scan_run_gamma = str(uuid.uuid4())
        logger.info(f"▶️ [SCAN 3] Commencing Scan Run Gamma ({scan_run_gamma}) - Added 3rd Flaw")
        
        cursor.execute(
            """
            INSERT INTO scan_runs (id, repository_id, commit_sha, triggered_by, status)
            VALUES (%s, %s, 'HEAD', 'manual', 'completed');
            """,
            (scan_run_gamma, real_repo_id)
        )
        
        findings_scan_3 = findings_scan_1 + [
            {
                "file_path": "backend\\vulnerable_canary.py",
                "finding_type": "hardcoded_secrets",
                "severity": "high",
                "evidence": "db_password = 'SUPER_SECRET_LOCAL_ADMIN_CREDS_999'"
            }
        ]

        for item in findings_scan_3:
            fingerprint = generate_finding_fingerprint(real_repo_id, item["file_path"], item["finding_type"], item["evidence"])
            cursor.execute(
                """
                INSERT INTO findings (id, scan_run_id, agent_name, finding_type, severity, confidence_score, evidence, golden_set_match)
                VALUES (%s, %s, 'Agent 2: Security Scanning Agent', %s, %s, 85, %s, FALSE)
                ON CONFLICT (id) DO UPDATE SET scan_run_id = EXCLUDED.scan_run_id;
                """,
                (fingerprint, scan_run_gamma, item["finding_type"], item["severity"], item["evidence"])
            )
        db.pg_conn.commit()
        print_table_state(cursor, "SCAN 3 (RUN GAMMA)")

    db.close_connections()

if __name__ == "__main__":
    run_simulation()