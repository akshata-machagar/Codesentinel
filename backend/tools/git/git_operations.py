# backend/tools/git/git_operations.py
import os
import stat
import shutil
import logging
from git import Repo

logger = logging.getLogger("codesentinel.git_operations")

def remove_readonly(func, path, excinfo):
    """Clear the read-only bit on Windows to force-remove stubborn .git files."""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception as e:
        logger.debug(f"Permission correction handler bypassed for path {path}: {e}")

class GitCloner:
    def __init__(self):
        user_home = os.path.expanduser("~")
        # Invariant safe path completely out of Uvicorn auto-reload scan scope
        self.base_clone_dir = os.path.join(user_home, ".codesentinel", "runtime_repos")
        os.makedirs(self.base_clone_dir, exist_ok=True)

    def clone_repository(self, repo_url: str, commit_sha: str = "HEAD") -> str:
        """Clones a remote repository to an absolute path out of Uvicorn workspace boundaries."""
        repo_name = repo_url.split("/")[-1].replace(".git", "")
        target_path = os.path.join(self.base_clone_dir, repo_name)

        if os.path.exists(target_path):
            logger.info(f"Purging pre-existing repository blueprints detected at {target_path}...")
            # Use remove_readonly fallback handler to guarantee successful deletions on Windows
            shutil.rmtree(target_path, onerror=remove_readonly)
            
            # Double check isolation boundary states
            if os.path.exists(target_path):
                logger.warning(f"Directory handle locked by active process. Rotating workspace target name.")
                target_path = f"{target_path}_fallback"
                shutil.rmtree(target_path, ignore_errors=True)

        logger.info(f"Initiating repository replication tracking line: {repo_url}...")
        repo = Repo.clone_from(repo_url, target_path)

        if commit_sha and commit_sha != "HEAD":
            logger.info(f"Configuring workspace focus state to target commit SHA: {commit_sha}...")
            repo.git.checkout(commit_sha)

        logger.info(f"Repository successfully cloned to absolute localized path: {target_path}")
        return target_path

git_cloner = GitCloner()