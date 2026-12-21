"""Package only the pure M5 declaration compiler, preserving original sources."""
import ast
from pathlib import Path


def render():
    parts = ['"""Generated from M5 with extract_m8.py."""', 'import ast\nfrom dataclasses import dataclass']
    for module, names in [('semantic', ['Declaration', 'imports_from_tree']),
                          ('git_dsr', ['declarations']), ('catalog_p5', ['compile_file'])]:
        source = Path(module + '.py').read_text(encoding='utf-8-sig')
        nodes = {n.name:n for n in ast.parse(source).body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
        for name in names:
            node = nodes[name]
            start = (node.decorator_list or [node])[0].lineno - 1
            parts.append('\n'.join(source.splitlines()[start:node.end_lineno]))
    return '\n\n\n'.join(parts) + '\n'


if __name__ == '__main__':
    Path('cortex/_compiler.py').write_text(render(), encoding='utf8')
