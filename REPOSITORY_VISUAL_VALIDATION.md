# Visual validation

| Local README capture | Light | Dark |
|---|---|---|
| Desktop · 1040 × 900 | [Light desktop](docs/previews/top-light-1040.png) | [Dark desktop](docs/previews/top-dark-1040.png) |
| Mobile · 390 × 900 | [Light mobile](docs/previews/top-light-390.png) | [Dark mobile](docs/previews/top-dark-390.png) |

![Desktop opening with the Relay mark and the installation example](docs/previews/top-dark-1040.png)

The captures use Chrome 159.0.8154.108, markdown-it-py in GFM-like mode and github-markdown-css 5.9.0. External requests were blocked and count badges replaced by text links. The walkthrough was expanded for the full-page checks. These are local approximations. GitHub's sanitizer, image proxy, anchors and native mobile clients require a published branch for confirmation.

## Inspection

* All four layouts loaded the local images with no page-wide horizontal overflow. Desktop selects light or animated dark artwork. The initial mobile rendering shrank the subtitle excessively. A compact static wordmark now replaces the illustrated panel below 561 CSS pixels. Long commands scroll inside their code block.
* The dark hero changed between captures 700 ms apart. Emulated reduced motion selected the static vector on desktop. The optional terminal replay has a final static frame and [plain transcript](.github/assets/terminal.txt). Motion support varies by renderer.
* All 28 SVGs passed XML and local Chrome text-bound checks. Each carries an accessible name. The small chart labels may require zoom. [Data tables](benchmarks/README.md), descriptive alt text and compatibility tables preserve the findings without color or motion. Screen reader behavior has not been independently tested.
* The 32 files in the asset directory total 482,888 bytes. The animated hero is 9,081 bytes. Its PNG fallback is 184,313 bytes. The [social card](.github/assets/cortex-social-preview.png) is 220,288 bytes at 1280 × 640. These are file sizes. Only selected images load on the README.
* The [drawing and capture instructions](REPOSITORY_DESIGN_SYSTEM.md) reproduce the assets. Recheck source selection and image paths after publication. The CI label links to Actions without asserting a result.

![Social preview](.github/assets/cortex-social-preview.png)
