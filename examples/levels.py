"""演示用例，观察多个连续分支与嵌套深度的区别。"""
def label(points):
    if points >= 100:
        return "A+"

    if points >= 95:
        return "A"

    if points >= 90:
        return "A-"

    if points >= 85:
        return "B+"

    if points >= 80:
        return "B"

    if points >= 75:
        return "B-"

    if points >= 70:
        return "C+"

    if points >= 65:
        return "C"

    if points >= 60:
        return "C-"

    if points >= 55:
        return "D+"

    if points >= 50:
        return "D"

    if points >= 45:
        return "D-"

    if points >= 40:
        return "E+"

    if points >= 35:
        return "E"

    if points >= 30:
        return "E-"

    if points >= 20:
        return "F+"

    if points >= 10:
        return "F"

    return "F-"
