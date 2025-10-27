from __future__ import annotations 
from flask import Flask, render_template, request, jsonify 
import ast, operator, math 
app = Flask(__name__) 
# Allowed operators 
BIN_OPS = { 
  ast.Add: operator.add, 
  ast.Sub: operator.sub, 
  ast.Mult: operator.mul, 
  ast.Div: operator.truediv, 
  ast.FloorDiv: operator.floordiv, 
  ast.Mod: operator.mod, 
  ast.Pow: operator.pow, 
}

UNARY_OPS = { 
ast.UAdd: operator.pos, 
ast.USub: operator.neg, 
}

# Allowed names & functions 
ALLOWED_NAMES = { 
  "pi": math.pi, 
  "e": math.e, 
} 

ALLOWED_FUNCS = { 
 "sqrt": math.sqrt, 
 "sin": math.sin, 
 "cos": math.cos, 
 "tan": math.tan, 
 "log": math.log, # natural log by default 
 "exp": math.exp, 
 "abs": abs, 
 "round": round, 
} 

class SafeEvalError(Exception): 
    pass 
def _eval(node: ast.AST): 
    if isinstance(node, ast.Expression): 
       return _eval(node.body)
    # Numbers (Python 3.8+: Constant for int/float) 
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)): 
       return node.value 
    # Binary operations 
    if isinstance(node, ast.BinOp) and type(node.op) in BIN_OPS: 
        left = _eval(node.left) 
        right = _eval(node.right) 
        op_func = BIN_OPS[type(node.op)] 
        # Guard div by zero 
        if op_func in (operator.truediv, operator.floordiv, operator.mod) and right == 0: 
            raise ZeroDivisionError("Division by zero") 
        return op_func(left, right) 
 
    #Unary +/-
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPS: 
        return UNARY_OPS[type(node.op)](_eval(node.operand)) 
 
    # Parentheses are implicit in AST structure 
 
    # Names (constants) 
    if isinstance(node, ast.Name): 
        if node.id in ALLOWED_NAMES: 
            return ALLOWED_NAMES[node.id] 
        raise SafeEvalError(f"Unknown name: {node.id}") 
 
    # Function calls (only whitelisted) 
    if isinstance(node, ast.Call): 
        if isinstance(node.func, ast.Name) and node.func.id in ALLOWED_FUNCS: 
            func = ALLOWED_FUNCS[node.func.id] 
            if node.keywords: 
                raise SafeEvalError("No keyword arguments allowed") 
            args = [_eval(arg) for arg in node.args] 
            return func(*args) 
        raise SafeEvalError("Function not allowed") 
 
    raise SafeEvalError("Unsupported expression") 
 
def safe_eval(expr: str) -> float | int: 
    try: 
        # Normalize × and ÷ to * and / 
        expr = (expr or "").replace("×", "*").replace("÷", "/") 
        tree = ast.parse(expr, mode="eval") 
        result = _eval(tree) 
        # Int-like floats -> int 
        if isinstance(result, float) and result.is_integer(): 
            return int(result) 
        return result 
    except ZeroDivisionError as zde: 
        raise 
    except Exception as e: 
        raise SafeEvalError(str(e)) from e 
 
@app.route("/") 
def index(): 
    return render_template("index.html") 
 
@app.route("/api/calc", methods=["POST"]) 
def api_calc(): 
    data = request.get_json(silent=True) or {} 
    expr = data.get("expr", "") 
    try: 
        result = safe_eval(expr) 
        return jsonify({"ok": True, "result": result}) 
    except ZeroDivisionError:
         return jsonify({"ok": False, "error": "Division by zero"}), 400 
    except SafeEvalError as e: 
        return jsonify({"ok": False, "error": f"Invalid expression: {e}"}), 400 
 
if __name__ == "__main__": 
    app.run(debug=True) 
 