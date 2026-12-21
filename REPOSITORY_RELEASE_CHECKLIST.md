# Owner release checklist

## Local review

- [ ] Review `git diff --stat de7c730...HEAD` in the public checkout on `design/repository-transformation`. Keep the research checkout separate.
- [ ] Review [captures](REPOSITORY_VISUAL_VALIDATION.md), [benchmark caveats](benchmarks/README.md), [integration boundaries](docs/integrations.md) and [rights proposal](docs/licensing.md).
- [ ] Confirm the proposed public text and files. Decide on licensing separately. The current text states that licensing remains pending.

## Publish only with approval

From the reviewed public checkout, verify that origin is `https://github.com/vanshhshh/cortex.git`. Stop for review if main has advanced since the baseline.

```powershell
git status --short --branch
git remote get-url origin
git fetch origin main
git rev-parse origin/main
git diff --check origin/main...HEAD
git push -u origin design/repository-transformation
```

Open `https://github.com/vanshhshh/cortex/compare/main...design/repository-transformation?expand=1`. Choose **Create pull request**, title it **Present Cortex Generation I with working examples and reproducible evidence**, and complete the template with the [validation results](REPOSITORY_TRANSFORMATION_REPORT.md). Review the rendered branch README on GitHub including theme changes, mobile fallback, animation and count badges. Check both Validate jobs and the changed file list. After approval to merge, select **Squash and merge** and confirm. Verify main and its workflow run. Leave any package release and site deployment for separate decisions.

## Optional metadata, separate approval required

In **About → Edit**, use this description and these topics. Leave the website unset.

> Persistent semantic workspace infrastructure and research into context efficiency, memory continuity and computational reuse.

`ai-infrastructure` `llm` `context-engineering` `mcp` `ai-agents` `semantic-memory` `developer-tools` `incremental-computation` `artificial-intelligence` `research` `python` `knowledge-representation`

Under **Settings → General → Social preview**, upload the [1280 × 640 PNG](.github/assets/cortex-social-preview.png) using [GitHub's instructions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview). Check the crop. No visibility, protection or account changes are needed.
