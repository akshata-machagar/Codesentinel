# backend/tools/security/llm_verifier.py
import httpx
import logging

logger = logging.getLogger("codesentinel.security.llm")

class OllamaSecurityVerifier:
    def __init__(self, model_name: str = "deepseek-coder:6.7b", host_url: str = "http://127.0.0.1:11434"):
        self.model_name = model_name
        self.endpoint = f"{host_url}/api/generate"

    def verify_vulnerability(self, finding_type: str, evidence: str) -> bool:
        """Asks deepseek-coder to review the syntax string and verify if it's a security flaw."""
        prompt = (
            f"### Instruction:\n"
            f"Analyze this line of code for an active '{finding_type}' vulnerability.\n"
            f"Code Line: {evidence}\n\n"
            f"Is this code safe or vulnerable? Respond with exactly one word: 'YES' if it is a vulnerability, or 'NO' if it is safe. Do not output anything else.\n\n"
            f"### Response:\n"
        )
        
        try:
            # We explicitly add a structured error catcher right at the boundary connection level
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    self.endpoint,
                    json={
                        "model": self.model_name,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.0,
                            "num_predict": 4
                        }
                    }
                )
                
            if response.status_code == 200:
                raw_text = response.json().get("response", "").strip().upper()
                logger.info(f"🤖 DeepSeek Security Evaluation Output: '{raw_text}'")
                if "NO" in raw_text:
                    return False
                return True
            else:
                # STRICT FIX: Raise a clean runtime error instead of reverting to True
                raise RuntimeError(f"Ollama integration engine crashed with HTTP status {response.status_code}")
                
        except Exception as err:
            # STRICT FIX: Propagate the exception upward so the Orchestrator knows the LLM failed
            logger.error(f"❌ Critical LLM Engine Failure: {err}")
            raise RuntimeError(f"Agent 2 LLM Core offline or exhausted: {str(err)}")
        

local_ai_verifier = OllamaSecurityVerifier()