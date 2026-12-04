# 实验四复现

运行目录为仓库根目录，Python 3.11 以上。

```powershell
python -m pip install -e "./lab3[dev]" -r lab4/requirements-dev.txt
python lab4/run.py
```

`run.py` 先将 Git 基线源码提取到 `lab4/local/baseline/`，运行修复前回归与模糊测试，再扫描基线、修复版与隔离植入样例，最后运行全部测试及覆盖率。基线复现及静态工具的非零退出码写入日志。最终测试失败时脚本失败退出。实验记录、PDF 和提交包保存在本地忽略目录。

`fixtures/injected.py` 为隔离的故意缺陷样例。生产入口使用 `lab3/src/secondhand`，测试路径为 `lab3/tests` 和 `lab4/tests`。CI 配置位于 `.github/workflows/ci.yml`。
