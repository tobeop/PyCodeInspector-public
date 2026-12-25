def evaluate(issues, lines):
    weights = {"提示": 1, "警告": 3, "高风险": 5}
    if not lines:
        return None
    density = 1000 * sum(weights[i["severity"]] for i in issues) / lines
    return round(100 / (1 + density / 100), 2)
