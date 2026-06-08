import re
import math
import os
import requests

History  = "./Files/Calc_History.txt"
_WOLFRAM = "https://api.wolframalpha.com/v1/result"
_API_KEY = os.getenv("Wolfram_API") 

_SAFE_NAMES = {
    "abs": abs, "round": round,
    "sqrt": math.sqrt, "pow": math.pow,
    "pi": math.pi, "e": math.e,
}

def _History(question, answer):
    if question or answer:
        with open(History, "a+") as f:
            f.write(f"Q: {question}\nA: {answer}\n\n")

def _wolfram(query):
    if not _API_KEY:
        return None
    try:
        r = requests.get(
            _WOLFRAM,
            params={"appid": _API_KEY, "i": query, "units": "metric"},
            timeout=6
        )
        if r.status_code == 200 and r.text.strip().lower() != "wolfram alpha did not understand your input":
            return r.text.strip()
        return None
    except Exception:
        return None

def _safe_eval(expression):
    if not re.fullmatch(r"[\d\s\+\-\*\/\.\(\)\%\^sqrtabcdefghijklmnopqrstuvwxyz_,]+", expression):
        raise ValueError(f"Unsafe expression: {expression}")
    expression = expression.replace("^", "**")
    return eval(expression, {"__builtins__": {}}, _SAFE_NAMES)

def _word_to_expression(statement):
    s = statement.lower().strip()
    replacements = [
        (r"\bdivided by\b",                   "/"),
        (r"\btimes\b",                         "*"),
        (r"\bmultiply\b",                      "*"),
        (r"\bplus\b",                          "+"),
        (r"\badd\b",                           "+"),
        (r"\bminus\b",                         "-"),
        (r"\bsubtract\b",                      "-"),
        (r"\bto the power of\b",               "**"),
        (r"\bpowered by\b",                    "**"),
        (r"\bpower\b",                         "**"),
        (r"\bsquared\b",                       "** 2"),
        (r"\bcubed\b",                         "** 3"),
        (r"\bpercent of\b",                    "/ 100 *"),
        (r"\bpercent\b",                       "/ 100"),
        (r"\bsquare root of\s+([\d\.]+)",      r"SQRT(\1)"),
        (r"\broot of\s+([\d\.]+)",             r"SQRT(\1)"),
        (r"\bsqrt\s+(?:of\s+)?([\d\.]+)",     r"SQRT(\1)"),
    ]
    for pattern, symbol in replacements:
        s = re.sub(pattern, symbol, s)

    s = s.replace("SQRT(", "§(")
    s = re.sub(r"[a-zA-Z]+", " ", s)
    s = s.replace("§(", "sqrt(")
    return re.sub(r"\s+", " ", s).strip()

def _local(statement):
    try:
        return _format(_safe_eval(statement))
    except Exception:
        pass
    try:
        return _format(_safe_eval(_word_to_expression(statement)))
    except Exception:
        return None

def _format(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(round(value, 6))

def Calculator(statement):
    _History(statement, "")

    result = _wolfram(statement)
    if result:
        _History("", result)
        return result

    result = _local(statement)
    if result:
        _History("", result)
        return result

    return "Sorry, I couldn't work that out."