import os
import logging
from tree_sitter import Language, Parser

logger = logging.getLogger("codesentinel.parser_engine")

class CodeParserEngine:
    def __init__(self):
        self.parser = Parser()
        self.language = None
        self._bootstrap_python_grammar()

    def _bootstrap_python_grammar(self):
        """Binds the matching tree-sitter-python 0.21.0 grammar wheel components."""
        try:
            import tree_sitter_python as tspython
            
            # In 0.21.x, Language takes the raw capsule pointer and the language string name
            self.language = Language(tspython.language(), "python")
            self.parser.set_language(self.language)
            
            logger.info("Successfully bound synchronized 0.21.x Python grammar into the Parser stack.")
        except Exception as e:
            logger.critical(f"Catastrophic failure initializing tree-sitter grammar: {str(e)}")
            raise e
        
    def parse_source_file(self, file_path: str) -> dict:
        """Translates plain text source code files into structured grammatical AST matrices."""
        if not os.path.exists(file_path):
            return {"error": f"File {file_path} not found."}

        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            source_code = f.read()

        # Execute grammar parsing passes
        tree = self.parser.parse(bytes(source_code, "utf8"))
        root_node = tree.root_node

        findings = {
            "functions": [],
            "imports": [],
            "raw_text_length": len(source_code)
        }

        self._traverse_tree(root_node, findings, source_code)
        return findings

    def _traverse_tree(self, node, findings: dict, source: str):
        """Recursively parses syntax blocks seeking target architectural metrics."""
        if node.type == "function_definition":
            name_node = node.child_by_field_name("name")
            if name_node:
                func_name = source[name_node.start_byte:name_node.end_byte]
                func_body = source[node.start_byte:node.end_byte]
                findings["functions"].append({
                    "name": func_name,
                    "body": func_body,
                    "start_line": node.start_point[0] + 1,
                    "end_line": node.end_point[0] + 1
                })

        elif node.type in ["import_statement", "import_from_statement"]:
            findings["imports"].append(source[node.start_byte:node.end_byte].strip())

        for child in node.children:
            self._traverse_tree(child, findings, source)

code_parser = CodeParserEngine()