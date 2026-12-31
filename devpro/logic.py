"""Python logic slips read from the tree: a loop that cannot end and a function that sometimes returns nothing."""
import ast

from devpro.parsed import parse

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCTIONS, ast.Lambda, ast.ClassDef)
LOOPS = (ast.While, ast.For, ast.AsyncFor)
ENDS = {"exit", "quit", "_exit", "abort", "error", "fail", "skip"}  # sys.exit, parser.error, self.fail...
ENDLESS = ("média", "Laço que nunca termina", "Coloque um break, um return ou uma condição que mude")
SILENT = "Função às vezes não devolve nada (devolve None sem avisar)"


def _inside(statements):
    """Every node of these statements, without entering nested functions and classes."""
    pending = list(statements)
    while pending:
        node = pending.pop()
        yield node
        pending += [child for child in ast.iter_child_nodes(node) if not isinstance(child, SCOPES)]


def _ends(call):
    return isinstance(call, ast.Call) and getattr(call.func, "attr", getattr(call.func, "id", "")) in ENDS


def _breaks(body):
    """True when a break here leaves this loop (a break of an inner loop does not count)."""
    pending = list(body)
    while pending:
        node = pending.pop()
        if isinstance(node, ast.Break):
            return True
        if isinstance(node, SCOPES):
            continue
        pending += node.orelse if isinstance(node, LOOPS) else ast.iter_child_nodes(node)
    return False


def _leaves(loop):
    """Something in the body can stop the loop, or waits to be cancelled."""
    return _breaks(loop.body) or any(
        isinstance(n, (ast.Return, ast.Raise, ast.Yield, ast.YieldFrom, ast.Await, ast.Assert)) or _ends(n)
        for n in _inside(loop.body))


def _frozen(loop, function):
    """The condition only reads local values that nothing in the loop can change."""
    test = loop.test
    if any(not isinstance(n, (ast.Name, ast.Constant, ast.Compare, ast.BoolOp, ast.UnaryOp, ast.BinOp,
                              ast.operator, ast.boolop, ast.unaryop, ast.cmpop, ast.expr_context))
           for n in ast.walk(test)):
        return False
    names = {n.id for n in ast.walk(test) if isinstance(n, ast.Name)}
    args = function.args
    local = {a.arg for a in args.posonlyargs + args.args + args.kwonlyargs}
    local |= {n.id for n in _inside(function.body) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    shared = {name for n in ast.walk(function) if isinstance(n, (ast.Global, ast.Nonlocal)) for name in n.names}
    if not names or names - local or names & shared:
        return False
    for node in _inside(loop.body):
        if isinstance(node, ast.Name) and node.id in names and not isinstance(node.ctx, ast.Load):
            return False
        if isinstance(node, ast.Call):  # a list or object handed away can be changed there
            reach = [node.func, *node.args, *(k.value for k in node.keywords)]
            if any(isinstance(n, ast.Name) and n.id in names for part in reach for n in ast.walk(part)):
                return False
        if isinstance(node, (ast.Attribute, ast.Subscript, ast.Assign)):
            target = node.value
            if isinstance(target, ast.Name) and target.id in names:
                return False
    return True


def _falls(statements):
    """True when running these statements can reach the line after them."""
    return all(_passes(s) for s in statements)


def _passes(node):
    if isinstance(node, (ast.Return, ast.Raise)):
        return False
    if isinstance(node, ast.Expr):
        return not _ends(node.value)
    if isinstance(node, ast.Assert):
        return not (isinstance(node.test, ast.Constant) and not node.test.value)
    if isinstance(node, ast.If):
        return _falls(node.body) or _falls(node.orelse)
    if isinstance(node, ast.While) and isinstance(node.test, ast.Constant) and node.test.value:
        return _breaks(node.body)
    if isinstance(node, LOOPS):
        return _breaks(node.body) or _falls(node.orelse)
    if isinstance(node, (ast.With, ast.AsyncWith)):
        return _falls(node.body)
    if isinstance(node, ast.Try) or type(node).__name__ == "TryStar":
        if not _falls(node.finalbody):
            return False
        return (_falls(node.body) and _falls(node.orelse)) or any(_falls(h.body) for h in node.handlers)
    if type(node).__name__ == "Match":
        catch_all = any(type(c.pattern).__name__ == "MatchAs" and c.pattern.pattern is None and not c.guard
                        for c in node.cases)
        return not catch_all or any(_falls(c.body) for c in node.cases)
    return True


def _allows_none(annotation):
    if annotation is None:
        return True
    text = ast.unparse(annotation)
    return any(word in text for word in ("None", "Optional", "Any", "object", "NoReturn", "Never"))


def _missing(function):
    inside = list(_inside(function.body))
    if any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in inside):
        return None
    values = [n.value for n in inside if isinstance(n, ast.Return) and n.value is not None
              and not (isinstance(n.value, ast.Constant) and n.value.value is None)]
    typed = not _allows_none(function.returns)
    # "return self.reply()" only leaves early: without a type, a returned call proves nothing
    if not (values if typed else [v for v in values if not isinstance(v, ast.Call)]) or not _falls(function.body):
        return None
    severity = "média" if typed else "baixa"
    return (function.lineno, severity, SILENT, "Termine com um return; se None é de propósito, escreva return None")


def python_rules(text):
    tree, every = parse(text)
    if not tree:
        return
    owner = {}  # loop -> the closest function around it
    for function in every:
        if isinstance(function, FUNCTIONS):
            found = _missing(function)
            if found:
                yield found
            owner.update({node: function for node in _inside(function.body) if isinstance(node, ast.While)})
    for node in every:
        if not isinstance(node, ast.While) or _leaves(node):
            continue
        if isinstance(node.test, ast.Constant):
            if node.test.value:
                yield (node.lineno, *ENDLESS)
        elif node in owner and _frozen(node, owner[node]):
            yield (node.lineno, *ENDLESS)
