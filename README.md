# LaTeX Live Renderer

Browser-side live LaTeX formula rendering for Claude Code conversations. Write Markdown + LaTeX, watch it render in real-time.

## Quick Start

```bash
python latex_live.py
# Browser opens at http://localhost:8765
# Write to latex_output.md → auto-refreshes
```

Or one-shot mode:
```bash
echo "E = mc^2, \mathbb{Z}_t[x]/(\Phi_m(x))" | python latex_renderer.py
```

## Features

- **Live auto-refresh**: Browser polls every 500ms, renders within 1s
- **China-friendly CDN**: BootCDN primary, jsDelivr fallback
- **Zero dependencies**: Pure Python standard library
- **Full LaTeX support**: Inline `$...$`, display `$$...$$`, standard AMS math
- **Markdown parsing**: Headings, tables, blockquotes, code blocks

## Installation

No pip install needed. Just copy the files to your project:

```bash
cp latex_live.py latex_renderer.py /path/to/your/project/
```

Or install as a Claude Code skill:
```
/skill install <this-repo>
```

## License

MIT
