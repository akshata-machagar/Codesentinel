import re
import logging

logger = logging.getLogger("codesentinel.security.patterns")

class OWASPRegexMatcher:
    def __init__(self):
        # Optimized regex patterns with flexible spacing and string handling
        self.rules = {
            "sql_injection": {
                "patterns": [
                    # Matches direct f-string execution blocks with flexible whitespaces
                    re.compile(r"\.execute\s*\(\s*f\s*[\"'].*\{.*\}.*[\"']\s*\)"), 
                    # Matches legacy format (%) query substitutions
                    re.compile(r"\.execute\s*\(\s*[\"'].*%s.*[\"']\s*%\s*.*\)"), 
                    # Matches standard .format query structures
                    re.compile(r"\.execute\s*\(\s*[\"'].*\{\}.*[\"']\.format\s*\(.*\)"),
                    # Generic lookup rule for query strings directly containing active f-string concatenations
                    re.compile(r"(query|sql|sql_str)\s*=\s*f\s*[\"'].*\{.*\}.*[\"']")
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