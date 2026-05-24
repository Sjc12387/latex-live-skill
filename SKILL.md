---
name: latex-live
description: Live browser-side LaTeX formula rendering with Markdown. Start an HTTP server that watches a content file for changes, serves a MathJax-enabled page, and auto-refreshes via polling. Use when discussing math-heavy cryptography/algebra topics, or when you need real-time formula preview alongside conversation.
---

# LaTeX Live Renderer

A local HTTP server providing live browser-side LaTeX formula rendering. Write Markdown + LaTeX to `latex_output.md`, the browser auto-refreshes within 500ms.

## Quick Start

```bash
python latex_live.py
```

Browser opens at `http://localhost:8765`. Keep it open alongside your conversation.

## How It Works

```
latex_output.md  ──(poll 500ms)──▶  Browser (MathJax 3 + BootCDN)
     ▲                                  │
     │  Write Markdown+LaTeX            │  Renders $...$ / $$...$$
     │                                  ▼
   Claude / User              Typeset formulas with MathJax
```

## Included Files

| File | Purpose |
|------|---------|
| `latex_live.py` | HTTP server (port 8765) with `/` and `/poll` endpoints, Markdown→HTML converter |
| `latex_renderer.py` | One-shot renderer — pipe text via stdin, opens a temporary HTML in browser |
| `SKILL.md` | This skill definition |

## Usage Modes

### Live Server (recommended for ongoing discussion)

```bash
python latex_live.py            # Default port 8765
python latex_live.py --port 8888
python latex_live.py --no-browser
```

The status bar shows MathJax loading state (green = ready), last update time, and update count.

### One-Shot Renderer

```bash
echo "E = mc^2" | python latex_renderer.py
python latex_renderer.py notes.md
```

## Supported Syntax

- Inline math: `$...$` or `\(...\)`
- Display math: `$$...$$` or `\[...\]`
- Standard LaTeX: `\mathbb`, `\frac`, `\sum`, `\text`, `\bmod`, `\left\lfloor`, `\right\rceil`, etc.
- Markdown: headings (`#` ~ `####`), tables, blockquotes (`>`), code blocks

## Dependencies

- Python 3.7+ (standard library only — no pip install needed)
- Internet access for MathJax CDN (BootCDN primary, jsDelivr fallback)
