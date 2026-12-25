# -*- coding: utf-8 -*-
"""构建入口。

Chrome 无头打印由外层 PowerShell 调用，不走 Python 子进程——
某些环境下 Python 派生的 Chrome 会静默失败（rc=0 但不落盘）。
"""
import sys
import build_html as B


def main():
    step = sys.argv[1] if len(sys.argv) > 1 else "prepare"
    if step == "prepare":
        B.prepare()
        print(f"HTML 就绪 -> {B.HTML_PATH}")
        print(f"下一步：Chrome 打印到 {B.PDF_RAW}")
    elif step == "finish":
        print("DONE ->", B.finish())
    else:
        raise SystemExit(f"未知步骤：{step}（prepare | finish）")


if __name__ == "__main__":
    main()
