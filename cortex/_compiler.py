"""Generated from M5 with extract_m8.py."""


import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class Declaration:
    module: str
    line: int
    end_line: int
    start_byte: int
    end_byte: int


def imports_from_tree(tree):
    result = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module != "__future__":
            names = [node.module]
        else:
            continue
        result.extend(Declaration(name, node.lineno, node.end_lineno,
                                  node.col_offset, node.end_col_offset) for name in names)
    return result


def declarations(tree):
    """Static module declarations and class methods. No dynamic resolution."""
    facts = []
    functions = (ast.FunctionDef, ast.AsyncFunctionDef)
    for node in tree.body:
        if isinstance(node, (ast.ClassDef, *functions)):
            facts.append(("class" if isinstance(node, ast.ClassDef) else "function",
                          node.name, node.lineno))
            if isinstance(node, ast.ClassDef):
                for child in node.body:
                    if isinstance(child, functions):
                        facts.append(("method", node.name+"."+child.name, child.lineno))
    return facts


def compile_file(source):
    tree = ast.parse(source)
    result = declarations(tree)
    result.extend(("import", item.module, item.line) for item in imports_from_tree(tree))
    return sorted(result)
