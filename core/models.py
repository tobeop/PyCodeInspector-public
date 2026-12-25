from dataclasses import dataclass

RULES = {
    "R001": ("未使用局部变量", "提示"),
    "R002": ("未使用导入", "提示"),
    "R003": ("函数过长", "警告"),
    "R004": ("参数过多", "提示"),
    "R005": ("嵌套过深", "警告"),
    "R006": ("圈复杂度过高", "警告"),
    "R007": ("可变默认参数", "高风险"),
    "R008": ("不可达代码", "警告"),
}


@dataclass(frozen=True)
class Config:
    length: int = 50
    params: int = 5
    depth: int = 4
    complexity: int = 10
    enabled: tuple = tuple(RULES)
    exclude_dirs: tuple[str, ...] = ()


@dataclass(frozen=True)
class Finding:
    file: str
    line: int
    rule: str
    title: str
    severity: str
    detail: str
    advice: str
    snippet: str
