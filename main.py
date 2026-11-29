from dataclasses import dataclass
import math
from typing import Optional
import re
from  fastmcp import FastMCP
import sympy as  sp
mcp = FastMCP("Scientific Calculator")
@dataclass
class CalculationResult:
    success:True
    expression:str
    exact_result:Optional[str]
    decimal_result:Optional[float]
    error:Optional[str]
SAFE_FUNCTIONS = {
    "sqrt": sp.sqrt,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "asin": sp.asin,
    "acos": sp.acos,
    "atan": sp.atan,
    "log": sp.log,
    "exp": sp.exp,
    "abs": sp.Abs,
}
SAFE_CONSTANTS = {
    "pi": sp.pi,
    "e": sp.E,
}
def normalize_expressions(expression:str)->str:
    expression = expression.strip()
    replacements = {
        "×": "*",
        "÷": "/",
        "−": "-",
        "π": "pi",
        "^": "**",
    }
    for old,new in  replacements.items():
        expression = expression.replace(old,new)
        return expression
def validate_expression(expression:str,variables:dict[str,dict])->None:
    if not expression:
        raise ValueError("Expression cannot be empty")
    if len(expression)>500:
        raise ValueError("Expression is to large")
    if re.search(r"""['"\[\]{}:;@\\]""",expression):
        raise ValueError("Unsupported Characters in the expression")
    identifiers = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expression)
    allowed_names = set(SAFE_FUNCTIONS)|set(SAFE_CONSTANTS)|set(variables)
    unknown_name  = set(identifiers)-allowed_names
    if unknown_name:
        raise ValueError(
            "Unknown name(s) ", ".join(sorted(unknown_name))"
        )
@mcp.tool
def evaluate_expression(expression: str,precision: int = 10,variables: Optional[dict[str, float]] = None) -> CalculationResult:
    """
    Evaluate a safe mathematical expression.
    Examples:sqrt(2),3*pi/4,sin(pi/6),2*(3.2e-19),3*x + 5
    """
    variables = variables or {}
    try:
        if not 1 <= precision <= 50:
            raise ValueError("Precision must be between 1 and 50.")
        normalized = normalize_expressions(expression)
        validate_expression(normalized, variables)

        local_symbols = {
            **SAFE_FUNCTIONS,
            **SAFE_CONSTANTS,
        }

        for name, value in variables.items():
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name):
                raise ValueError(f"Invalid variable name: {name}")

            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"Invalid value for variable: {name}")

            local_symbols[name] = sp.Float(value)

        result = sp.sympify(
            normalized,
            locals=local_symbols,
        )

        if result.free_symbols:
            missing = ", ".join(
                sorted(str(symbol) for symbol in result.free_symbols)
            )
            raise ValueError(
                f"Expression still contains variables: {missing}"
            )

        exact_result = str(sp.simplify(result))
        approximate_result = sp.N(result, precision)

        decimal_result = None
        if approximate_result.is_real:
            decimal_result = float(approximate_result)

        return CalculationResult(
            success=True,
            expression=normalized,
            exact_result=exact_result,
            decimal_result=decimal_result,
            error=None,
        )

    except Exception as error:
        return CalculationResult(
            success=False,
            expression=expression,
            exact_result=None,
            decimal_result=None,
            error=str(error),
        )


if __name__ == "__main__":
    mcp.run()
# Test the calculation logic before connecting it to Qwen:
print(evaluate_expression("2 + 3"))
print(evaluate_expression("sqrt(4)"))
print(evaluate_expression("1/3", precision=20))
print(evaluate_expression("sin(pi/6)"))
print(evaluate_expression("3*x + 5", variables={"x": 2}))
print(evaluate_expression("__import__('os').getcwd()"))
print(evaluate_expression("1/0"))
