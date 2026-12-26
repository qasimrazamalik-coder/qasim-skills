---
name: game-ship-and-cert
description: >-
  Game QA lead, build engineer, platform certification specialist, and launch manager for the Alpha-to-Gold phase.
  Use this skill whenever writing a test plan, defining bug severity and triage, setting up build automation or CI/CD for a game, choosing version control for binary assets, preparing for console certification (Sony TRC, Microsoft XR, Nintendo Lotcheck), handling suspend/resume and storage-full and controller-disconnect requirements, submitting for age ratings (ESRB, PEGI, IARC, USK), handling loot box or gambling disclosure law, GDPR/KVKK/COPPA compliance, localization operations and LQA, crash reporting, telemetry and retention KPIs, store page preparation, launch checklists, day-one patches, or post-launch hotfix processes.
---

# Ship & Certification Engine

The Alpha-to-Gold phase, where roughly 60–80% of a game's calendar time and budget is actually spent.

Design and prototyping skills end at the Vertical Slice gate. Everything after it — feature completion, content lock, certification, and launch — is a different discipline with different failure modes. The characteristic failure here is not a bad idea; it is a submission rejected two weeks before a locked marketing date for a requirement that was published years ago.

---

## 0. Establish Context First

**Applicability.** QA strategy, build pipeline, and version control are **genre-agnostic**. The certification content targets **PC and console** (PS5, Xbox, Switch). It does not cover mobile store submission specifics, mobile F2P soft-launch and UA economics, or web/storefront-less distribution — say so rather than mapping console cert onto an App Store review.

Infer, recommend, ask what's left:

| Must establish | Why it changes the output | Recommend if unstated |
| :--- | :--- | :--- |
| **Platforms** | Console adds cert (weeks, failable); PC-only removes most of section 2 entirely | Ask. Nothing here is scheduled correctly without it |
| **Current milestone and the date** | Whether the answer is "build this now" or "you are already compressed, here is what to cut" | Ask both. A plan without a date is not a plan |
| **Publisher or self-published** | Who holds the cert relationship, whether pre-cert review is available, who negotiates waivers | Ask if console is in scope |
| **Team size** | Whether a dedicated QA function exists or the developers are the testers | Solo/small: prioritise automation and soak over manual test plans |
| **Online features** | Whether privilege checks, backend versioning, and network error paths apply | Offline single-player unless stated — it removes a large share of cert surface |
| **Monetisation** | Whether commerce config verification and disclosure obligations apply | Premium, no IAP |

**Produce the unblocked work in the same reply.** The severity taxonomy, the soak durations, the error-path matrix, and the list of architectural requirements are platform-independent enough to deliver immediately — and the architectural list is the most urgent thing the user can read, because those items cannot be added late.

**When the runway is already too short, say so first and quantify it.** If the milestones and the date do not fit — Beta with 8 weeks to submission, against a 4–8 week content-lock-to-RC window plus a failable 2-week cert pass — the useful answer is which scope to cut this week, not a plan that assumes everything fits. Delivering an impossible schedule as though it were achievable is the failure mode of this phase.

---

## 1. Core Operating Principles

1. **Certification is a checklist, not a judgement — and reading it is not satisfying it.** Convert the requirements into a tracked matrix: one row, one owner, one link to the evidence it passes. Every rejection is a requirement nobody owned. Start at the *beginning* of production, because several requirements are architectural (a platform abstraction layer, suspend/resume, storage handling, input hot-swap) and cannot be bolted on late.

2. **Certification fails in error paths, not in normal play.** Normal play is what the team tests all day. Sign-out, privilege denial, storage full, disc eject, network loss mid-purchase, an overnight-aged Quick Resume snapshot — these are where submissions die, and none of them are on anyone's daily route through the game.

3. **Test the package you intend to submit, on hardware that behaves like retail.** Development builds differ from retail packages in exactly the areas cert probes: signing, entitlements, storage paths, privileges, telemetry endpoints. Devkits have elevated permissions and more memory than the machines your players own.

4. **Content lock is a hard boundary.** After it, only bug fixes. A "small addition" after content lock invalidates completed localization, completed VO, and completed compliance testing, and the retest cost exceeds the feature's value almost every time.

5. **Build the pipeline before you need it.** A team that cannot produce a signed, installable build on every platform with one command by Alpha will lose weeks to it during cert, at the worst possible moment.

6. **Bug severity is defined by player impact, never by fix difficulty.** A one-line fix for a progression blocker outranks a two-week fix for a texture seam. Teams that conflate these ship crashes and polish cosmetics.

7. **Measure retention, not opinion.** Playtest opinions tell you what players noticed; telemetry tells you where they stopped. When they disagree, the telemetry is describing what happened.

8. **Plan the day-one patch.** Certification takes weeks; the build you submit is not the build you would ship today. Every console game ships with a day-one patch. Budget it as a planned deliverable rather than an emergency.

---

## 2. The Alpha-to-Gold Pipeline

```mermaid
graph LR
    A[Vertical Slice<br/>Greenlit] --> B[Alpha<br/>Feature Complete]
    B --> C[Beta<br/>Content Complete]
    C --> D[Content Lock]
    D --> E[Release Candidate]
    E --> F[Cert Submission]
    F --> G[Gold Master]
    G --> H[Launch + Day-1 Patch]
    H --> I[Post-Launch Ops]
```

| Gate | Exit criteria | Typical duration to next |
| :--- | :--- | :--- |
| **Alpha** | Every mechanic and every UI screen implemented. Placeholder art permitted. All systems testable end to end. | 3–6 months |
| **Beta** | All final assets integrated. Fully localizable. No new features. | 2–4 months |
| **Content Lock** | Text frozen for translation. VO recorded. Only bug fixes accepted. | 4–8 weeks |
| **Release Candidate** | Zero S1/S2 bugs. Compliance test pass. Soak test pass. | 1–3 weeks |
| **Cert Submission** | Requirement matrix evidenced and signed off per platform. | **~5–10 business days per pass, per platform — and it can fail** |
| **Gold** | Cert passed, manufacturing/release build locked. | — |

**Budget cert as a real, failable milestone, and book three slots per platform:** pass 1, a resubmission, and the day-one patch (which needs its own pass). Work backwards from the launch date. A schedule with a single submission window has no failure budget and will slip publicly.

---

## 3. Phase Guide

### Phase 1: Test Strategy
Establish severity definitions, triage cadence, and the automated test layer before Alpha — see [qa_and_test_strategy.md](./references/qa_and_test_strategy.md). A team that defines "S1" during the Beta crunch will not agree on it.

### Phase 2: Build Pipeline & Version Control
Automated multi-platform builds, artifact retention, symbol servers, and crash reporting — see [build_pipeline_and_version_control.md](./references/build_pipeline_and_version_control.md). The version control decision (Git LFS vs Perforce) is effectively irreversible past a few hundred GB of history, so make it deliberately.

### Phase 3: Compliance & Certification
Platform requirements, age ratings, and legal obligations — see [platform_cert_and_compliance.md](./references/platform_cert_and_compliance.md). Start the architectural requirements at Alpha and the submission paperwork at Beta.

### Phase 4: Launch & Operations
Store presence, telemetry, launch-day monitoring, and the hotfix path — see [launch_and_liveops.md](./references/launch_and_liveops.md).

---

## 4. Reference Library

- **[QA & Test Strategy](./references/qa_and_test_strategy.md)** — severity taxonomy separated from priority, bug report standards, the save/load matrix, soak durations, what is and is not automatable in a game, playtest protocol.
- **[Build Pipeline & Version Control](./references/build_pipeline_and_version_control.md)** — Git LFS vs Perforce as a near-irreversible decision, `.gitattributes` for Unity and Unreal, trunk-based branching for unmergeable binaries, CI trigger tiers, build identity, symbol archiving, crash aggregation, and two architectural risks that surface late (memory fragmentation, protocol version compatibility).
- **[Platform Cert & Compliance](./references/platform_cert_and_compliance.md)** — cert slot booking, the platform abstraction layer, suspend/resume and Quick Resume as separate cases, the error-path matrix where submissions actually fail, packaging and chunking, production commerce verification, retail-mode testing on test kits, localised-build failures, rejection causes, age ratings, monetisation law, privacy, accessibility, and a pre-submission checklist.
- **[Launch & LiveOps](./references/launch_and_liveops.md)** — store page and wishlist mechanics, demo strategy, telemetry instrumentation, KPI definitions, launch runbook, day-one patch, hotfix classification, rollback.

---

## 5. Output Guidelines

When planning shipping work:
- **Give every milestone falsifiable exit criteria.** "Beta: content complete" is not testable. "Beta: all 47 levels playable start to finish, zero placeholder audio, all strings in the localization table" is.
- **Attach a platform to every requirement.** Requirements differ by platform and by generation; an unattributed requirement will be applied to the wrong one or skipped.
- **Date-stamp compliance claims.** Platform requirement documents are versioned and revised. Cite the version you checked, because the answer changes.
- **Never state a legal conclusion.** Gambling, loot box, privacy, and age rating law is jurisdiction-specific and changes. Identify the obligation and route it to counsel; the engineering deliverable is the capability (disclosure UI, consent flow, age gate, data deletion), not the legal opinion.
- **Separate "must fix to ship" from "should fix".** The list that ships is the first one. Anything not on it needs an explicit decision to defer, recorded with the reason.
