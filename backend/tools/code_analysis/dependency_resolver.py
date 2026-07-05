# backend/tools/code_analysis/dependency_resolver.py
import os
import re
import logging

logger = logging.getLogger("codesentinel.tools.dependencies")

class DependencyResolver:
    def __init__(self):
        # Regular expression to isolate package names and clean version qualifiers
        self.req_pattern = re.compile(r"^([a-zA-Z0-9_\-\[\]]+)\s*==\s*([0-9a-zA-Z\.\-\*]+)")

    def parse_requirements(self, cloned_dir: str) -> list:
        """Searches for a requirements.txt file and extracts dependency version definitions."""
        dependencies = []
        target_path = os.path.join(cloned_dir, "requirements.txt")
        
        if not os.path.exists(target_path):
            logger.info("ℹ️ No requirements.txt file found in the repository root folder.")
            return dependencies

        try:
            with open(target_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    # Skip comment blocks and empty lines
                    if not line or line.startswith("#"):
                        continue
                    
                    match = self.req_pattern.match(line)
                    if match:
                        package_name = match.group(1).strip()
                        package_version = match.group(2).strip()
                        dependencies.append({
                            "package": package_name,
                            "version": package_version
                        })
            logger.info(f"📋 Dependency resolver successfully mapped {len(dependencies)} third-party packages.")
        except Exception as e:
            logger.error(f"Failed to execute package dependency parser loop: {e}")
            
        return dependencies

dependency_resolver = DependencyResolver()