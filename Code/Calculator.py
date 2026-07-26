import os
import math

import requests

from Backbone import Calc_History_File

History = Calc_History_File
Wolfram = "https://api.wolframalpha.com/v1/result"
API_Key = os.getenv("Wolfram_API")

Eval_Keys = {
    "abs": abs, "round": round,
    "sqrt": math.sqrt, "pow": pow,
    "pi": math.pi, "e": math.e,
}

def Log(question, answer):
    if question or answer:
        try:
            with open(History, "a") as f:
                f.write(f"Q: {question}\nA: {answer}\n\n")
        except Exception:
            pass

def Format(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, (int, float)):
        return str(round(value, 6))
    return str(value)

def Evaluate(expression):
    expression = expression.replace("^", "**")
    return eval(expression, {"__builtins__": {}}, Eval_Keys)

def Local_Calculate(statement):
    try:
        return Format(Evaluate(statement))
    except Exception:
        return None

def Wolfram_Calculate(query):
    if not API_Key:
        return None
    try:
        r = requests.get(
            Wolfram,
            params={"appid": API_Key, "i": query, "units": "metric"},
            timeout=6,
        )
        if r.status_code == 200 and "did not understand" not in r.text.lower():
            return r.text.strip()
    except Exception:
        return None
    return None

def Calculator(statement):
    statement = (statement or "").strip()
    if not statement:
        return "I didn't catch the expression"

    result = Local_Calculate(statement)
    if result is None:
        result = Wolfram_Calculate(statement)

    if result:
        # one clean Q/A pair per calculation, instead of two half-empty entries
        Log(statement, result)
        return result

    return "Sorry, I couldn't work that out."