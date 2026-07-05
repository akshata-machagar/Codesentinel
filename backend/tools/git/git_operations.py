import os
import shutil
import stat
import logging
from git import Repo

logger = logging.getLogger("codesentinel.git_operations")

def remove_readonly(func, path, excinfo):
    """OnError handler to clear read-only attributes on Windows files during rmtree."""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception as e:
        logger.debug(f"Failed to clear permission flag for {path}: {e}")

class GitIngestionManager:
    def __init__(self, storage_root: str = "cloned_repos"):
        self.storage_root = os.path.abspath(storage_root)
        os.makedirs(self.storage_root, exist_ok=True)

    def clone_repository(self, repo_url: str, commit_sha: str = None) -> str:
        """Clones a remote repository or updates a local folder to a targeted commit safely."""
        repo_name = repo_url.split("/")[-1].replace(".git", "")
        target_path = os.path.join(self.storage_root, repo_name)

        # ABSOLUTE FIX FOR WINDOWS: FORCE PURGE AND OVERRIDE READ-ONLY PERMISSIONS
        if os.path.exists(target_path):
            logger.info(f"Purging pre-existing repository blueprints detected at {target_path}...")
            try:
                shutil.rmtree(target_path, onerror=remove_readonly)
                logger.info("Stale repository footprints deleted successfully.")
            except Exception as rmtree_err:
                logger.warning(f"Standard rmtree failed ({rmtree_err}), trying alternative naming cleanup...")
                # Secondary fallback block if handles are locked by system processes
                import uuid
                stale_repath = target_path + "_" + uuid.uuid4().hex[:6]
                try:
                    os.rename(target_path, stale_repath)
                    shutil.rmtree(stale_repath, onerror=remove_readonly)
                except Exception as rename_err:
                    logger.error(f"Failed to isolate stale directory path: {rename_err}")

        try:
            logger.info(f"Initiating repository replication tracking line: {repo_url}...")
            repo = Repo.clone_from(repo_url, target_path)
            
            if commit_sha and commit_sha != "HEAD":
                logger.info(f"Configuring workspace focus state to target commit SHA: {commit_sha}...")
                repo.git.checkout(commit_sha)
                
            logger.info(f"Repository successfully cloned to localized path: {target_path}")
            return target_path
        except Exception as e:
            logger.error(f"Failure during repository ingest sequence: {e}")
            raise e

git_cloner = GitIngestionManager()