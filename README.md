# Portfolio Desk

[Interactive manual](https://portfolio-desk-3hy.pages.dev/manual/) · [Open the demo](https://portfolio-desk-3hy.pages.dev/) · [Research roadmap](docs/research-roadmap.md)

**Which project deserves the next block of analyst time?** Portfolio Desk helps a research team compare three fictional small-molecule opportunities, inspect the evidence behind each one and test how a change in capacity affects the decision.

With 12 analyst days, the partner review leads. At 29 days, the portfolio extension moves ahead. Two records still disagree about its rights. The team has to decide whether to proceed, pause or investigate.

[![Portfolio Desk showing the research brief and the effect of analyst capacity on three project scores](docs/images/workspace.png)](https://portfolio-desk-3hy.pages.dev/)

## Try the case

The [five-part manual](https://portfolio-desk-3hy.pages.dev/manual/) runs a separate practice exercise. Switch between Thai and English or choose the light or dark theme. Use the arrow keys to change lessons, or to adjust a focused slider.

1. **Discover** — Select *Prioritize projects*. Move from 12 to 32 analyst days. Watch where the leading line changes.
2. **Evaluate** — Open memo A. Check its source version, the disputed claim and the missing evidence.
3. **Decide** — Choose *Hold*, then revisit the decision and choose *Research more*. Only *Go* and *Research more* allow a plan.
4. **Execute** — Approve a version, change the time limit and see why a fresh approval is required. Run the study.
5. **Learn** — Inspect the results. In the [workspace](https://portfolio-desk-3hy.pages.dev/), record a review note and export the dossier as JSON before closing the tab.

![Workflow from brief to decision, approval, calculation and reviewed learning, including the branches for a hold and a revised plan](docs/images/workflow.svg)

<details>
<summary>View the interactive lesson and a completed dossier</summary>

![Manual with a capacity slider and live scores at 32 days](docs/images/manual.png)

![Reviewed synthetic decision with scenario totals, plan version, result digest and run history](docs/images/dossier.png)

</details>

## What the calculation means

The [scoring model](study.py) weights strategic fit, file readiness and available capacity. Each missing analyst day reduces the capacity score by five points, down to zero. The default weights are 40, 30 and 30. Evidence coverage and unresolved questions remain visible alongside the score.

The worker evaluates 41 capacity settings and 51 choices each for fit and readiness weights. The remaining weight goes to capacity. Integer arithmetic keeps ties exact. The [reference implementation](oracle.py) separately enumerates the daily counts.

| Sole leader or tie | Scenarios |
| --- | ---: |
| A — Portfolio extension | 25,236 |
| B — Partner review | 47,073 |
| C — Archive review | 34,176 |
| Two or more leaders | 156 |
| **Total** | **106,641** |

The totals describe this fixed grid. Changing the brief changes the baseline or the fixed-weight sweep. The full grid still covers every setting. These are designed scenarios with no estimated probabilities, clinical outcomes or legal conclusions.

## Choose a workspace

| | Public demo | Local application |
| --- | --- | --- |
| Runtime | Static files on Cloudflare Pages, browser Web Worker | FastAPI, SQLite and a bounded Python subprocess |
| Records | Synthetic presets in the current tab | Local database, versioned plans and audit history |
| Access | No account, illustrative approvals | Server-side project and role checks |
| Recovery | Reload keeps records and marks interrupted work for review | Durable run records, cancellation and one approved retry |

**Use synthetic data only.** The public site has no application database or account API. The web host receives ordinary asset requests. Demo records stay in browser session storage, and appearance and language preferences use local storage. A duplicated tab or restored browser session may retain a copy. Use *Reset demo* on shared devices. Browser state and exported digests cannot authenticate a person or certify a decision. The local server is intended for a trusted desktop with one process per database.

## Run locally

Tested on Windows with Python 3.12, Node.js 24 for syntax checks and installed Google Chrome for browser tests. The requirements pin direct dependencies. The UI runs without a JavaScript build step.

~~~powershell
git clone https://github.com/siriponsri/drug-discovery.git
cd drug-discovery
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-test.txt
python demo.py
~~~

Open [the isolated local demo](http://127.0.0.1:8766/) or [its manual](http://127.0.0.1:8766/manual/). Any local visitor can switch sample roles in this mode. Use Ctrl+C to stop the process.

For keyed mode, run `python app.py` and open [the local workspace](http://127.0.0.1:8765/). Select the North portfolio lead and use the corresponding lead key created on first start in `%LOCALAPPDATA%\PortfolioDesk\access.json`. Keep that file private. The keyed and demo applications use separate databases and cookies. Keep both bound to loopback.

## Verify the release

~~~powershell
python -m pytest -q test_desk.py test_regressions.py
python browser_test.py
python replicate.py
python verify.py
~~~

The browser test uses a disposable database, exercises a failed attempt and retry, tests denied access and saves a dossier to `evidence/`. Replication reads that dossier, replays the study and compares 60,000 scores across 10,000 generated portfolios. Run the commands in order. Reruns replace local test outputs.

To reproduce the public build, start a static server with these commands.

~~~powershell
python build_public.py
python -m http.server 8784 --bind 127.0.0.1 --directory dist
~~~

In another activated terminal, run `python check_public.py`. For the hosted checks, including response headers, use `python check_public.py https://portfolio-desk-3hy.pages.dev`. Tests cover keyboard navigation, revised approvals, cancellation, interrupted reload, real retries, a second visitor, reset and exported result parity at desktop and mobile widths.

Only the allowlisted output of [build_public.py](build_public.py) goes to Cloudflare Pages. Deployments use Direct Upload from `dist/`. Pushing source to GitHub alone does not deploy the site.

## Research and license

The [18-month plan](docs/research-roadmap.md) proposes a comparison with an equivalent spreadsheet, independent review of the decisions and replication at a second site. Validation with human participants remains future work.

Distributed under the [Apache License 2.0](LICENSE).
