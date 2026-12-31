# Research roadmap

**Proposed study over 18 months**

Can a versioned evidence workflow help Thai research teams produce a defensible portfolio decision more often than a spreadsheet containing the same information?

The contribution to test is the link between a claim, a source version, an approved calculation and a reviewed decision. A team may reasonably defer a highly ranked option if its evidence conflicts. A score alone cannot establish a correct decision.

## What we can reproduce today

The [three fictional memos](../study.py) form one designed example. At weights of 40 for fit, 30 for readiness and 30 for capacity, the lead changes from C to B at 11 analyst days and from B to A at 29. At 32 days A scores 92.00 while its rights evidence remains disputed.

The [worker](../ui/calculate.js) enumerates 41 day settings and 2,601 weight pairs per setting. [The independent reference](../oracle.py) checks daily counts, including ties. The [replication script](../replicate.py) also generates 10,000 fictional three-option portfolios with seed 20261231. On the recorded run, all 60,000 individual scores agreed with a separate decimal implementation. In 3,371 generated portfolios, the set of leaders differed between 12 and 32 days. Input distributions were chosen for code testing. Both grid counts and generated portfolios describe the model under specified inputs. Neither supplies a human sample size or a real-world success rate.

## Milestones and decisions

| Period | Work | Evidence needed to advance |
| --- | --- | --- |
| Months 1–2 | Freeze version 1, define evidence fields, commission independent reproduction and catalogue disagreements. | A second analyst can reconstruct each saved result from the exported snapshot. Explain every discrepancy before testing users. |
| Months 3–4 | Create 30 proposed case pairs matched by difficulty, including ties, missing sources, contradictory rights and changed capacity. Prepare equivalent Thai and English instructions. | Independent reviewers agree on acceptable actions and required evidence before seeing participant outputs. Revise ambiguous cases and reserve unseen pairs for confirmation. |
| Months 5–6 | Obtain institutional ethics determination, site agreement and consent as applicable. Pilot with a proposed 8–12 planners or pharmacists on synthetic tasks only. | Report comprehension failures, time burden, discordant pairs and clustering. Freeze the rubric, minimum important improvement, sample size and analysis plan before confirmation. |
| Months 7–12 | Run a randomized crossover study at two or more Thai sites if feasible. Counterbalance tool order within site and experience level. Use different matched cases in each period. | Keep an allocation log, record withdrawals and incomplete decisions, and apply the frozen rubric with masked adjudication. Keep the pilot separate. |
| Months 13–15 | Replicate on new cases at a held-out site and test alternate penalty slopes and weight bounds. | Publish site-level effects, uncertainty and failure examples, including cases where the spreadsheet performs better. Limit generalization to observed settings. |
| Months 16–18 | Archive versioned protocols, code, a synthetic example and an aggregate results table. Prepare a paper with the study team. | Complete authorship, disclosure, permissions, reproducibility and journal checks. Report null or adverse findings under the same protocol. |

Human participation, recruitment and new data collection remain proposals. The public demo collects no study responses. Use separately authorized research infrastructure for any participant data. Store identities separately from pseudonymous responses, agree on retention before consent and release only cleared aggregates and synthetic materials.

## Comparison and analysis

**Control.** Provide a spreadsheet with the same sources, formula, day limits, fields, time allowance and practice duration. Use equivalent orientation in both arms. Each participant sees a given case once. Strip tool-specific formatting from the review packet. Ask two raters to score it independently, with a third resolving disagreements.

**Primary endpoint.** The fraction of assigned cases with a defensible decision by the time limit. A pass requires an allowed disposition, a verifiable source and version for each decisive claim, explicit acknowledgement of every prespecified critical gap, and a consistent calculation when one is required. For Hold or Stop the rubric can accept a documented reason without a run. Freeze all criteria and time limits before enrollment.

**Secondary endpoints.** Measure traceable claims divided by required claims, missed contradictions, attempts to act after a material change, time including corrections, task abandonment, and inter-rater agreement before adjudication. Describe disagreements by type. Report usability feedback separately.

**Analysis.** Estimate the marginal difference in pass rates in percentage points with 95% intervals. Account for repeated observations by participant and case using a mixed-effects logistic model with period, sequence and site terms. Simulate power from pilot discordance, participant and case variance, attrition and a stakeholder-defined minimum important difference. Prespecify a fallback for sparse data. Treat timeouts as failures, distinguish technical loss from withdrawal, and report missing-data bounds. Repeat using first-period data to assess learning effects. Mark all unplanned subgroups as exploratory.

**Decision rule.** Advance to a controlled operational pilot only if the lower confidence bound exceeds the agreed minimum improvement and critical errors satisfy a separately agreed safety margin. If uncertainty spans that threshold, report the result as inconclusive. A favorable usability rating cannot override missing provenance or invalid approvals.

## Thailand-based publication options

These are editorial fit assessments. A Thailand-based publisher may operate an international journal. Confirm institutional eligibility and the current TCI list for the submission year before relying on any classification.

1. **[Journal of Applied Informatics and Technology](https://ph01.tci-thaijo.org/index.php/jait)** is the first choice for a comparative applied-informatics paper. Mahasarakham University publishes the journal in English. Its [FAQ](https://ph01.tci-thaijo.org/index.php/jait/faq) reports no author charges and requires transparent disclosure of generative AI use. Human authors must verify the work and its references. Include the controlled evaluation, replication package and negative cases.
2. **[Journal of Information Science and Technology](https://ph02.tci-thaijo.org/index.php/JIST/about)** is an option for a Thai-language account of the workflow and user evaluation. The journal also accepts English. Fees, current indexing tier and AI rules remain unverified. Confirm them with the [submission guidance](https://ph02.tci-thaijo.org/index.php/JIST/about/submissions) and editorial office before selecting it under a zero-fee requirement.
3. **[ECTI Transactions on Computer and Information Technology](https://ph01.tci-thaijo.org/index.php/ecticit)** is a more demanding alternative for a technical paper if there is a novel method and a strong benchmark. Its journal page lists English, free publication and an 8–10 page two-column format. It limits generative AI to disclosed language editing. Researchers must develop the scientific content and interpret findings themselves. Keep this planning note out of the manuscript.

Recheck scope, fees, indexing, AI policy and blind-review requirements immediately before submission. Choose one venue at a time. No manuscript has been submitted and no acceptance is implied.
