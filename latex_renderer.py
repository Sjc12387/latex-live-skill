#!/usr/bin/env python3
"""LaTeX 数学公式渲染器 —— 将含 $...$ / $$...$$ 的文本转为浏览器中可读的 HTML。

用法:
    python latex_renderer.py                          # 交互模式：输入文本，Ctrl+Z 结束
    python latex_renderer.py input.md                 # 从文件读取
    echo "E = mc^2" | python latex_renderer.py        # 管道输入
"""

import sys
import tempfile
import webbrowser
from pathlib import Path

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LaTeX Render</title>
<script id="MathJax-script" async
  src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js">
</script>
<script>
MathJax = {
  tex: {
    inlineMath: [['$', '$'], ['\\(', '\\)']],
    displayMath: [['$$', '$$'], ['\\[', '\\]']],
    processEscapes: true
  },
  options: {
    skipHtmlTags: ['script', 'noscript', 'style', 'textarea', 'pre', 'code']
  }
};
</script>
<style>
  body {
    max-width: 860px;
    margin: 40px auto;
    padding: 0 24px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans", sans-serif;
    font-size: 15px;
    line-height: 1.75;
    color: #1a1a1a;
    background: #fff;
  }
  pre { background: #f5f5f5; padding: 16px; border-radius: 6px; overflow-x: auto; }
  code { background: #f0f0f0; padding: 2px 5px; border-radius: 3px; font-size: 0.9em; }
  pre code { background: none; padding: 0; }
  blockquote {
    border-left: 3px solid #4a90d9;
    margin: 0;
    padding: 4px 16px;
    color: #555;
    background: #f8faff;
  }
  h1,h2,h3,h4 { margin-top: 1.5em; margin-bottom: 0.5em; }
  table { border-collapse: collapse; width: 100%; margin: 1em 0; }
  th, td { border: 1px solid #ddd; padding: 8px 12px; text-align: left; }
  th { background: #f5f5f5; }
  hr { border: none; border-top: 1px solid #ddd; margin: 2em 0; }
  .header {
    padding: 8px 14px;
    background: #eef6ff;
    border-radius: 6px;
    font-size: 13px;
    color: #4a90d9;
    margin-bottom: 24px;
  }
</style>
</head>
<body>

<div class="header">
  LaTeX Renderer &mdash; 按 <code>Ctrl+S</code> 保存为 HTML，或直接阅读。
</div>

<!-- CONTENT -->
</body>
</html>"""


def render(text: str, open_browser: bool = True) -> str:
    """将 Markdown+LaTeX 文本嵌入 HTML，返回 HTML 文件路径。"""

    # 处理 Markdown 基本结构，同时保留 LaTeX
    html_body = convert_markdown_lite(text)

    html = HTML_TEMPLATE.replace("<!-- CONTENT -->", html_body)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".html", delete=False, encoding="utf-8"
    ) as f:
        f.write(html)
        path = f.name

    if open_browser:
        webbrowser.open(f"file:///{path.replace(chr(92), '/')}")

    return path


def convert_markdown_lite(text: str) -> str:
    """极简 Markdown → HTML 转换（不触碰 $ 内部的 LaTeX）。"""
    lines = text.splitlines()
    out = []
    in_code_block = False
    in_table = False
    table_rows = []

    for line in lines:
        # 代码块
        if line.strip().startswith("```"):
            if not in_code_block:
                in_code_block = True
                out.append("<pre><code>")
            else:
                in_code_block = False
                out.append("</code></pre>")
            continue

        if in_code_block:
            out.append(escape_html(line))
            continue

        # 表格收集
        if line.strip().startswith("|") and line.strip().endswith("|"):
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(line)
            continue
        else:
            if in_table:
                out.append(render_table(table_rows))
                table_rows = []
                in_table = False

        # 标题
        if line.startswith("#### "):
            out.append(f"<h4>{escape_html(line[5:])}</h4>")
        elif line.startswith("### "):
            out.append(f"<h3>{escape_html(line[4:])}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{escape_html(line[3:])}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{escape_html(line[2:])}</h1>")
        # 水平线
        elif line.strip() in ("---", "***", "___"):
            out.append("<hr>")
        # 引用
        elif line.startswith("> "):
            out.append(f"<blockquote>{escape_html(line[2:])}</blockquote>")
        # 空行
        elif line.strip() == "":
            out.append("<br>")
        # 普通段落
        else:
            out.append(f"<p>{escape_html(line)}</p>")

    if in_table and table_rows:
        out.append(render_table(table_rows))

    return "\n".join(out)


def render_table(rows: list[str]) -> str:
    """将 Markdown 表格行转为 HTML table。"""
    html = "<table>\n"
    for i, row in enumerate(rows):
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        tag = "th" if i == 0 else "td"
        html += "<tr>"
        for c in cells:
            if all(ch in "- :" for ch in c):
                continue  # 跳过分隔行
            html += f"<{tag}>{escape_html(c)}</{tag}>"
        html += "</tr>\n"
    html += "</table>\n"
    return html


def escape_html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main():
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
        if path.exists():
            text = path.read_text(encoding="utf-8")
        else:
            print(f"文件不存在: {path}")
            sys.exit(1)
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        print("LaTeX 渲染器 —— 输入文本 (含 $...$ / $$...$$ 公式)，按 Ctrl+Z 回车结束：")
        text = sys.stdin.read()

    if not text.strip():
        print("没有输入内容。")
        sys.exit(1)

    output_path = render(text)
    print(f"\n已在浏览器中打开: {output_path}")


if __name__ == "__main__":
    main()
