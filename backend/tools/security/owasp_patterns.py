import re
import logging

logger = logging.getLogger("codesentinel.security.patterns")

class OWASPRegexMatcher:
    def __init__(self):
        # High-leverage rules mapping vulnerable f-strings or non-parameterized raw execution lines
        self.rules = {
            "sql_injection": {
                "patterns": [
                    re.compile(r"\.execute\s*\(\s*f[\"'].*\{.*\}[\"']\s*\)"), # f-string execution
                    re.compile(r"\.execute\s*\(\s*[\"'].*%s.*[\"']\s*%\s*\(?.*\)?\s*\)"), # string modulation format %
                    re.compile(r"\.execute\s*\(\s*[\"'].*\{\}.*[\"']\.format\s*\(.*\)\s*\)") # explicit .format string execution
                ],
                "description": "Risk of SQL Injection via raw string concatenation inside query execute function call boundary.",
                "severity": "critical"
            },
            "hardcoded_secrets": {
                "patterns": [
                    re.compile(r"(api_key|secret|password|token|jwt_secret)\s*=\s*[\"'][a-zA-Z0-9_\-]{16,}[\"']", re.IGNORECASE)
                ],
                "description": "Potential hardcoded authorization secret credential asset string discovered.",
                "severity": "high"
            }
        }

    def analyze_source_code(self, source_code: str) -> list:
        """Scans raw source text patterns line-by-line looking for signature violations."""
        findings = []
        lines = source_code.splitlines()

        for line_num, line in enumerate(lines, start=1):
            for finding_type, rule_def in self.rules.items():
                for pattern in rule_def["patterns"]:
                    if pattern.search(line):
                        findings.append({
                            "finding_type": finding_type,
                            "severity": rule_def["severity"],
                            "description": rule_def["description"],
                            "line_number": line_num,
                            "evidence": line.strip()
                        })
                        break # Prevent duplication flags on identical lines

        return findings

security_pattern_matcher = OWASPRegexMatcher()