# Branches, Pages and releases

`main` supplies the stable website. Develop each change on a feature branch and open a pull request against `main`. The **Test and build** job runs lint, checks formatting, measures test coverage, builds the site from the committed catalogs and validates local file links. Pull requests also exercise the three main views in Chromium. Run `make check` and `make browser-test` locally. For a browser preview, `make serve` serves the generated site at `http://127.0.0.1:8000/`.

## Before the first publication

1. Choose the Git history and commit author identity to publish. Check the branch histories for personal paths and email addresses. The `maintainer/` and `docs/research/` directories are visible to repository readers. Pages serves the contents of the generated `dist/` directory.
2. Include the [MIT license](../LICENSE) for the mapper’s original code and documentation and the [source credits](../DATA-SOURCES.txt) with each release. Credit RetroCatalog for its performance grades and the community Handhelds spreadsheet for its display and control data. If RetroCatalog requests removal of its grades, remove them from the source catalogs and importer, rebuild the profiles and site, and update the published downloads.
3. On GitHub, set the default branch to `main`. Require pull requests and the **Test and build** check on `main`, with branches up to date before merging. Create a PR label named `beta`.
4. When ready to publish, choose **Settings → Pages → Build and deployment → Source → GitHub Actions**. Set the Actions repository variable `PAGES_ENABLED` to `true`. Run **Publish Pages** from `main` for the first deployment. Check the resulting project URL and the Display Explorer with a device added from the picker. [GitHub Pages workflow settings](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

## Test a feature on beta

Apply `beta` to one open, trusted, same-repository PR targeting `main`. Each passing update uploads its built site. The publish workflow rebuilds and checks the current `main`, then assembles the tested PR files under `beta/` in the same Pages deployment. The beta page title and footer identify the PR and commit. Preview code runs on the same web origin as stable. Limit this label to changes you trust to serve there.

Open the project URL for stable or append `beta/` for the preview. Collections and mapping preferences are keyed by path. Remove the label or close the PR to retire its beta. A merge updates stable after checks pass. Reverting a merged PR through another PR rolls stable back.

If no single eligible PR has a passing artifact for its current commit, the deployment serves stable alone. The workflow log gives the reason. If two PRs are labeled, remove one label. If the artifact expired, remove and reapply the label to build it again. **Publish Pages** can also be run manually to reconcile the current selection. The publish job assembles static PR output without running PR code.

## Package a version

Use a release PR to set the next `major.minor.patch` in the root `VERSION` file. The footer reads this value. Run `make release` to test and produce `releases/retro-system-mapper-<version>.zip`. Packaging compares an existing same-version archive with the new build and reports a conflict if they differ.

After merging, tag the intended tested commit on `main` with the matching `v<version>`. Pushing that tag triggers **Release ZIP**, which checks the version and main history, tests a clean build and attaches the offline ZIP to a GitHub Release with generated notes. Tagging is independent of updating Pages. Keep the complete ZIP together when distributing it, including the model files and data credits.

## Later toolchain work

Local browser tests exercise the generated site before the beta upload. A hosted smoke test can also check the stable site, the labeled beta and a tagged offline release.
