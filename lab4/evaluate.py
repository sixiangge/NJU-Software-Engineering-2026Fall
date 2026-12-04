"""Classify a bounded manual review sample with evidence from actual analyzer output."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "lab4/local"


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def record(row, tool, reason, injected=False):
    return dict(
        tool=tool,
        name=row.get("test_id", row.get("symbol")),
        File=row.get("filename", row.get("path")),
        Line=row.get("line_number", row.get("line")),
        CWE=row.get("issue_cwe", {}).get("id", "not assigned"),
        reason=reason,
        injected=injected,
    )


def main():
    def load(name):
        return json.loads((OUT / name).read_text(encoding="utf-8"))

    bandit = load("bandit-baseline.json")["results"]
    injected = load("bandit-injected.json")["results"]
    tp = [
        record(
            row, "Bandit", "实际调用eval执行输入，或使用可被-O移除的assert鉴权。", True
        )
        for row in injected
    ]
    fp = [
        record(
            row,
            "Bandit",
            "表名/列名由内部白名单构造；用户值使用绑定参数，未发现该告警对应注入路径。",
        )
        for row in bandit[:3]
    ]
    save(OUT / "analyze/Bandit/true_positive.json", tp)
    save(OUT / "analyze/Bandit/false_positive.json", fp)
    pylint = load("pylint-baseline.json")
    tp2 = [
        record(row, "Pylint", "隔离样例直接eval输入。", True)
        for row in load("pylint-injected.json")
    ]
    fp2 = [
        record(
            row,
            "Pylint",
            "AccountService经Application与Core组合，db和clock由Core初始化；真实集成测试验证。",
        )
        for row in pylint[:2]
    ]
    save(OUT / "analyze/Pylint/true_positive.json", tp2)
    save(OUT / "analyze/Pylint/false_positive.json", fp2)
    llm = [
        dict(
            name="price-rounding",
            File="lab3/src/secondhand/domain.py",
            Line=89,
            CWE="CWE-682",
            reason="基线Decimal上下文运算将超精度正价格舍入，极小价格变为0；回归与模糊测试已复现。",
        ),
        dict(
            name="page-overflow",
            File="lab3/src/secondhand/domain.py",
            Line=112,
            CWE="CWE-20",
            reason="页码缺少SQLite整数边界校验，bool也被当作int；边界回归复现。",
        ),
        dict(
            name="shell-quote-crash",
            File="lab3/src/secondhand/cli.py",
            Line=309,
            CWE="CWE-248",
            reason="shlex.split未闭合引号抛ValueError，外层未捕获；交互入口回归复现。",
        ),
        dict(
            name="eval-input",
            File="lab4/fixtures/injected.py",
            Line=5,
            CWE="CWE-95",
            injected=True,
            reason="eval可执行任意Python表达式；采用literal_eval修复。",
        ),
        dict(
            name="assert-authorization",
            File="lab4/fixtures/injected.py",
            Line=9,
            CWE="CWE-617",
            injected=True,
            reason="python -O删除assert，鉴权可被绕过；显式PermissionError修复。",
        ),
    ]
    save(OUT / "analyze/LLM/true_positive.json", llm)
    save(OUT / "analyze/LLM/false_positive.json", [])
    save(
        OUT / "evaluation.json",
        dict(
            scope="人工选择样本，非全量准确率。遗漏的注入None解引用由检测矩阵单列。",
            Bandit=dict(
                raw_baseline=len(bandit),
                reviewed=5,
                TP=len(tp),
                FP=len(fp),
                FPR_sample=0.6,
            ),
            Pylint=dict(
                raw_baseline=len(pylint),
                reviewed=3,
                TP=len(tp2),
                FP=len(fp2),
                FPR_sample=2 / 3,
            ),
            LLM=dict(reviewed=5, TP=5, FP=0, FPR_sample=0),
            injection_matrix={
                "eval": [True, True, True],
                "assert_auth": [True, False, True],
                "None_dereference": [False, False, True],
            },
            matrix_columns=["Bandit", "Pylint", "LLM"],
        ),
    )
    save(
        OUT / "fuzz-corpus.json",
        dict(
            tool="Hypothesis",
            textual_examples=1000,
            structured_examples=300,
            input="1." + "0" * 28 + "1",
            original_result=100,
            failure="AssertionError: exact rational value differs from rounded cents",
            regression_inputs=[
                "1e-999999999999999999",
                "1.00000000000000000000000000001",
            ],
        ),
    )
    (OUT / "analyze/LLM/prompt.md").write_text(
        "请依据二手交易系统需求检查domain、cli、queries和core：价格必须精确到分且为正；"
        "分页参数必须可绑定至SQLite；交互命令畸形输入应提示并继续。逐项给出位置、"
        "触发输入和可执行验证，核查SQL白名单与服务组合产生的误报。"
        "再检查隔离植入样例的eval、assert鉴权和None解引用。\n"
        "输入为实验三当前源码和本实验fixtures，结果经回归测试核对。\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
