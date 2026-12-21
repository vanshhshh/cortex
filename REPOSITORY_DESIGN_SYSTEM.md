# Cortex design system

![Cortex wordmark](.github/assets/cortex-wordmark.svg)

## Choosing a mark

![Strata, Loop and Relay concepts](.github/assets/concepts.svg)

Strata shows storage but loses its identity at small sizes. Loop suggests recurrence but leaves out the direction of change. **Relay** puts the arrow inside two open C shapes. The outer line stands for retained state, the inner line for the current revision. The opening lets a change pass through both. The hero projects the same mark onto three connected planes.

Use the [dark](.github/assets/cortex-logo-dark.svg) or [light](.github/assets/cortex-logo-light.svg) tile for docs, [square avatar](.github/assets/cortex-avatar.png) for a circular crop, [icon](.github/assets/cortex-icon.svg) or [monochrome](.github/assets/cortex-mono.svg) on pale surfaces. Leave at least one arrowhead of space around the mark. Keep the original proportions. Use the symbol alone below 160 px of horizontal space.

## Color and type

| Role | Dark | Light |
|---|---|---|
| Canvas | `#080e19` | `#eff6ff` |
| Primary | `#f4f8ff` | `#0c203a` |
| Secondary | `#abc0d8` | `#395579` |
| Change path | `#67e8f9` | `#04668e` |

The wordmark uses six hand-defined paths. Figure labels use Arial, Helvetica or system sans. Technical annotations use Consolas or monospace. Markdown inherits GitHub typography. Keep the 24-unit grid faint. Reserve bright cyan for changes and endpoints. Pair status colors with explicit labels and put exact data in text beside charts.

## Artwork

* [Dark hero](.github/assets/cortex-banner.svg) moves dashes along traces using CSS when motion is allowed. The title stays fixed. [Light](.github/assets/cortex-banner-light.svg), [compact](.github/assets/cortex-banner-mobile.svg), [static vector](.github/assets/cortex-banner-static.svg) and [PNG](.github/assets/cortex-banner-static.png) cover other displays.
* [Social card](.github/assets/cortex-social-preview.png) uses a taller crop with room around the title.
* [Objectives](.github/assets/objectives.svg), [architecture](.github/assets/architecture.svg), [detail](.github/assets/architecture-detail.svg), [context](.github/assets/context-pipeline.svg), [memory](.github/assets/memory-lifecycle.svg) and [differential execution](.github/assets/differential-execution.svg) explain the data flow.
* [Clients](.github/assets/integration-map.svg), [benchmark](.github/assets/benchmark-overview.svg) and [roadmap](.github/assets/research-roadmap.svg) distinguish observation from intent. Update the source tables and drawings together.
* [Terminal](.github/assets/terminal-demo.svg) plays once using SVG opacity animation. It shows selected real output from a reinstall and temporary Python project. Idle time and pip build chatter are omitted. The [text transcript](.github/assets/terminal.txt) retains the commands and outcomes. Recording uses the active Python and suppresses pip version checks.

## Regenerate

Use a trusted checkout, local Chrome and a disposable Python 3.13 environment. Run in PowerShell from the root. The recording reinstalls the local package. The preview uses a separate output directory and npm CSS for local inspection only.

```powershell
python -m venv ../design-env
$py = "../design-env/Scripts/python.exe"
& $py -m pip install . playwright==1.66.1 markdown-it-py==4.4.0 linkify-it-py PyYAML jsonschema
npm install --prefix ../preview-css --ignore-scripts github-markdown-css@5.9.0
& $py tools/identity.py
& $py tools/diagrams.py
& $py tools/record.py
& $py tools/render.py
& $py tools/preview.py ../preview-new ../preview-css/node_modules/github-markdown-css/github-markdown.css
& $py tools/check.py
```

Review the diff before replacing captures in `docs/previews`. Keep tool environments outside commits. The checker reads Git's tracked path list and working files, so stage any new documentation or artwork first. It retrieves the hash-checked CFF schema. Font metrics and raster output depend on the browser and operating system.
