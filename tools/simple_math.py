"""Safe, deliberately small arithmetic parser for AURORA local calculations."""

import ast
import math
import operator


_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCTIONS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "abs": abs,
}
_CONSTANTS = {"pi": math.pi, "e": math.e}


def _evaluate(node):
    if isinstance(node, ast.Expression):
        return _evaluate(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 1000:
            raise ValueError("Exponent is too large.")
        return _BINARY[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_evaluate(node.operand))
    if isinstance(node, ast.Name) and node.id in _CONSTANTS:
        return _CONSTANTS[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        function = _FUNCTIONS.get(node.func.id)
        if function is None or node.keywords:
            raise ValueError("Unsupported function.")
        return function(*[_evaluate(arg) for arg in node.args])
    raise ValueError("Unsupported expression.")


def simple_math(text):
    """Return a result only when the entire input is a simple math expression."""
    candidate = text.strip().replace("^", "**")
    if not candidate or len(candidate) > 200:
        return None

    # Avoid intercepting natural-language questions.
    allowed_chars = set("0123456789.+-*/()% abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_")
    if any(char not in allowed_chars for char in candidate):
        return None
    if not any(char.isdigit() for char in candidate):
        return None

    try:
        tree = ast.parse(candidate, mode="eval")
        result = _evaluate(tree)
        if isinstance(result, complex) or not math.isfinite(float(result)):
            return None
        return f"\({candidate} = {result}\)"
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError):
        return None
