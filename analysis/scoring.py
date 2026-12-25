"""课程实验评分。保留逐条计权结果以便对照。"""

from collections import Counter

WEIGHTS = {"提示": 1, "警告": 3, "高风险": 5}
STRUCTURE = {"R003", "R004", "R005", "R006"}


def explain(issues, lines, *, enabled=True, partial=False):
    """同一函数的结构指标只取最高权重，独立问题仍逐条计算。"""
    counts = Counter()
    highest = {}
    overlap = 0
    for item in issues:
        severity = item["severity"]
        counts[severity] += 1
        if item.get("rule") in STRUCTURE:
            key = item["file"], item["line"]
            previous = highest.get(key, 0)
            current = WEIGHTS[severity]
            overlap += min(previous, current)
            highest[key] = max(previous, current)

    raw = sum(WEIGHTS[k] * count for k, count in counts.items())
    weight = raw - overlap
    valid = enabled and lines > 0

    def score(value):
        return round(100 / (1 + 10 * value / lines), 2) if valid else None

    return {
        "counts": {k: counts[k] for k in WEIGHTS},
        "weights": WEIGHTS.copy(),
        "raw_weight": raw,
        "overlap": overlap,
        "weight": weight,
        "density": round(1000 * weight / lines, 2) if valid else None,
        "original_score": score(raw),
        "score": score(weight),
        "small_sample": 0 < lines < 100,
        "partial": partial,
    }


def evaluate(issues, lines):
    return explain(issues, lines)["score"]
