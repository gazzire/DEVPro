"""Read each Python file once, however many rules look at it."""
import ast
from functools import lru_cache


@lru_cache(maxsize=1)
def parse(text):
    """(tree, every node of it); (None, ()) when Python cannot read the file."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None, ()
    return tree, tuple(ast.walk(tree))
