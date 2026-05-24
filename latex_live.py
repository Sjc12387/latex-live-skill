#!/usr/bin/env python3
"""Live LaTeX 渲染服务器 —— 自动检测 latex_output.md 变化并推送至浏览器。

用法:
    python latex_live.py                  # 默认端口 8765
    python latex_live.py --port 8888      # 自定义端口
    python latex_live.py --no-browser     # 不自动打开浏览器

启动后保持浏览器标签页打开，向 latex_output.md 写入内容即可实时渲染。
"""

import argparse
import http.server
import json
import os
import sys
import webbrowser
from pathlib import Path

CONTENT_FILE = Path(__file__).parent / "latex_output.md"


def convert_markdown_lite(text: str) -> str:
    """Markdown + LaTeX 混合文本 → HTML（不触碰 $ 内部的 LaTeX 语法）。"""
    lines = text.splitlines()
    out = []
    in_code_block = False
    in_table = False
    table_rows = []

    for line in lines:
        if line.strip().startswith("```"):
            if not in_code_block:
                in_code_block = True
                out.append("<pre><code>")
            else:
                in_code_block = False
                out.append("</code></pre>")
            continue

        if in_code_block:
            out.append(_escape(line))
            continue

        # 收集表格行
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(line)
            continue
        else:
            if in_table:
                out.append(_render_table(table_rows))
                table_rows = []
                in_table = False

        if line.startswith("#### "):
            out.append(f"<h4>{_escape(line[5:])}</h4>")
        elif line.startswith("### "):
            out.append(f"<h3>{_escape(line[4:])}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{_escape(line[3:])}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{_escape(line[2:])}</h1>")
        elif stripped in ("---", "***", "___"):
            out.append("<hr>")
        elif line.startswith("> "):
            out.append(f"<blockquote>{_escape(line[2:])}</blockquote>")
        elif stripped == "":
            out.append("<br>")
        else:
            out.append(f"<p>{_escape(line)}</p>")

    if in_table and table_rows:
        out.append(_render_table(table_rows))

    return "\n".join(out)


def _render_table(rows: list[str]) -> str:
    html = "<table>\n"
    for i, row in enumerate(rows):
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        tag = "th" if i == 0 else "td"
        html += "<tr>"
        for c in cells:
            if all(ch in "- :" for ch in c):
                continue
            html += f"<{tag}>{_escape(c)}</{tag}>"
        html += "</tr>\n"
    html += "</table>\n"
    return html


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# === HTML 页面模板 ===

INDEX_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Live LaTeX</title>
<script>
MathJax = {
  tex: {
    inlineMath: [['$', '$'], ['\\(', '\\)']],
    displayMath: [['$$', '$$'], ['\\[', '\\]']],
    processEscapes: true
  }
};
</script>
<script
  async
  src="https://cdn.bootcdn.net/ajax/libs/mathjax/3.2.2/es5/tex-mml-chtml.js"
  onload="var s=document.getElementById('mj-status');if(s){s.textContent='MathJax 已就绪';s.style.color='#22c55e';MathJax.typesetPromise().catch(function(){})}"
  onerror="var s=document.getElementById('mj-status');if(s){s.textContent='CDN 加载失败';s.style.color='#ef4444'}"
></script>
<style>
  * { box-sizing: border-box; }
  body {
    max-width: 900px;
    margin: 0 auto;
    padding: 32px 24px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans", sans-serif;
    font-size: 15px;
    line-height: 1.8;
    color: #1a1a1a;
    background: #fff;
  }
  .status-bar {
    position: sticky; top: 0; z-index: 10;
    display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
    padding: 8px 16px; margin: -32px -24px 24px -24px;
    background: #f8faff; border-bottom: 1px solid #e0e8f0;
    font-size: 13px; color: #555;
  }
  .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
  .dot.live { background: #22c55e; }
  .dot.waiting { background: #f59e0b; }
  .dot.error { background: #ef4444; }
  pre { background: #f5f5f5; padding: 16px; border-radius: 6px; overflow-x: auto; }
  code { background: #f0f0f0; padding: 2px 5px; border-radius: 3px; font-size: 0.9em; }
  pre code { background: none; padding: 0; }
  blockquote {
    border-left: 3px solid #4a90d9;
    margin: 0; padding: 4px 16px;
    color: #555; background: #f8faff;
  }
  h1,h2,h3,h4 { margin-top: 1.5em; margin-bottom: 0.5em; }
  table { border-collapse: collapse; width: 100%; margin: 1em 0; }
  th, td { border: 1px solid #ddd; padding: 8px 14px; text-align: left; }
  th { background: #f5f5f5; font-weight: 600; }
  hr { border: none; border-top: 1px solid #ddd; margin: 2em 0; }
  #content { min-height: 200px; }
  .empty-hint {
    text-align: center; color: #aaa; padding: 60px 20px;
    font-size: 15px; line-height: 2;
  }
  .empty-hint code { color: #888; }
</style>
</head>
<body>

<div class="status-bar">
  <span class="dot waiting" id="status-dot"></span>
  <span id="status-text">等待更新</span>
  <span style="flex:1"></span>
  <span id="mj-status" style="color:#f59e0b">MathJax 加载中...</span>
  <span>|</span>
  <span id="update-count"></span>
</div>

<div id="content">
  <div class="empty-hint">
    等待内容 &hellip;<br>
    向 <code>latex_output.md</code> 写入 Markdown + LaTeX 即可渲染。
  </div>
</div>

<script>
var lastTs = 0;
var updateCount = 0;

async function poll() {
  try {
    var resp = await fetch('/poll?t=' + lastTs);
    var data = await resp.json();
    if (data.changed) {
      document.getElementById('content').innerHTML = data.html;
      await renderMath();
      lastTs = data.timestamp;
      updateCount++;
      document.getElementById('status-dot').className = 'dot live';
      document.getElementById('status-text').textContent =
        '已更新 ' + new Date().toLocaleTimeString();
      document.getElementById('update-count').textContent =
        '更新: ' + updateCount;
    } else {
      document.getElementById('status-dot').className = 'dot live';
    }
  } catch (e) {
    document.getElementById('status-dot').className = 'dot waiting';
    document.getElementById('status-text').textContent = '连接中...';
  }
}

async function renderMath() {
  for (var i = 0; i < 300; i++) {
    if (window.MathJax && MathJax.typesetPromise) {
      await MathJax.typesetPromise();
      return;
    }
    await new Promise(function(r) { setTimeout(r, 100); });
  }
}

setInterval(poll, 500);
poll();
</script>
</body>
</html>"""


class LiveHandler(http.server.BaseHTTPRequestHandler):
    """处理 GET / (页面) 和 GET /poll (轮询) 两个端点。"""

    def do_GET(self):
        if self.path.startswith("/poll"):
            self._handle_poll()
        else:
            self._handle_index()

    def _handle_index(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(INDEX_HTML.encode("utf-8"))

    def _handle_poll(self):
        # 解析客户端传来的时间戳
        client_ts = 0.0
        if "?t=" in self.path:
            try:
                client_ts = float(self.path.split("?t=")[1].split("&")[0])
            except ValueError:
                pass

        # 读取内容文件
        try:
            mtime = os.path.getmtime(CONTENT_FILE)
        except OSError:
            mtime = 0.0

        changed = mtime > client_ts + 0.001

        if changed and CONTENT_FILE.exists():
            raw = CONTENT_FILE.read_text(encoding="utf-8")
            body = convert_markdown_lite(raw) if raw.strip() else (
                '<div class="empty-hint">'
                '文件为空 &hellip;<br>'
                '向 <code>latex_output.md</code> 写入 Markdown + LaTeX 即可渲染。'
                '</div>'
            )
        else:
            body = ""

        resp = {"changed": changed, "timestamp": mtime, "html": body}

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(resp).encode("utf-8"))

    def log_message(self, fmt, *args):
        # 抑制标准访问日志；过滤掉轮询请求
        if args and "/poll" in str(args[0]):
            return
        msg = fmt % args if args else fmt
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), msg))


def main():
    parser = argparse.ArgumentParser(description="Live LaTeX 渲染服务器")
    parser.add_argument("--port", type=int, default=8765, help="HTTP 端口 (默认 8765)")
    parser.add_argument("--no-browser", action="store_true", help="不自动打开浏览器")
    args = parser.parse_args()

    # 确保内容文件存在
    if not CONTENT_FILE.exists():
        CONTENT_FILE.write_text("", encoding="utf-8")

    server = http.server.HTTPServer(("127.0.0.1", args.port), LiveHandler)
    url = f"http://localhost:{args.port}"

    print(f"Live LaTeX 服务器已启动: {url}")
    print(f"内容文件: {CONTENT_FILE}")
    print("保持浏览器打开，写入内容文件即可自动刷新。Ctrl+C 停止。")

    if not args.no_browser:
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止。")
        server.server_close()


if __name__ == "__main__":
    main()
