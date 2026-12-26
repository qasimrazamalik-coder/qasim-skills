# Launch & LiveOps

Store presence, telemetry instrumentation, KPI definitions, the launch runbook, and the hotfix path.

---

## 1. Store Presence

The store page is a product surface, not marketing overhead. On a discovery-driven storefront it is the conversion funnel.

| Asset | Purpose | Common failure |
| :--- | :--- | :--- |
| **Capsule / key art** | The only thing most people ever see. Must read at thumbnail size | Detailed illustration that becomes mud at 231×87 px |
| **First trailer frame** | Autoplays as a still in many placements | Opening on a logo card instead of gameplay |
| **Trailer, first 6 seconds** | Decides whether the rest is watched | Studio logos, slow fade-ins, ambient establishing shots |
| **Short description** | Appears in search results and recommendations | Genre and hook absent; adjectives instead of nouns |
| **Screenshots** | Skimmed before text is read | UI-less "beauty shots" that misrepresent play |
| **Tags** | Drives algorithmic placement | Aspirational tags rather than accurate ones, which mismatches the audience and produces negative reviews |

### 1.1 Wishlists

On Steam specifically, wishlists are the primary pre-launch signal: they drive launch-day visibility, and launch-day visibility drives the majority of lifetime sales for most titles.

| Action | Effect |
| :--- | :--- |
| Page live early (6–12 months pre-launch) | Wishlists accumulate over the whole window; a page that goes live a month out forfeits most of it |
| Participate in themed festivals / Next Fest | The single largest wishlist events available to most developers |
| Demo during a festival | Substantially higher conversion than a demo at an arbitrary time |
| Announcement beats (trailer, milestone) | Each produces a spike; spacing them sustains momentum |

### 1.2 Demo strategy

| Decision | Guidance |
| :--- | :--- |
| Content | A self-contained slice with a real ending beat, not the first 20 minutes cut off mid-sentence |
| Length | 20–40 minutes. Long enough to convey the loop, short enough to finish in one sitting |
| Save carry-over | Carry progress into the full game if it does not distort the opening |
| Timing | Align with a festival. A demo outside one is a fraction of the reach |
| Retirement | Keep it up unless it misrepresents the current build; an outdated demo actively harms conversion |

**Instrument the demo.** Where players stop in a demo is the highest-quality design data you will get before launch, and it arrives while you can still act on it.

---

## 2. Telemetry Instrumentation

### 2.1 Instrument before you need it

Analytics added after launch cannot answer questions about launch. Ship the instrumentation with the game.

| Category | Events |
| :--- | :--- |
| **Lifecycle** | install, first launch, session start/end, quit location |
| **Progression** | level/chapter start, complete, fail, elapsed time, retry count |
| **Funnel** | tutorial step reached, first combat, first death, first upgrade, credits |
| **Economy** | currency earned/spent by source and sink, balance snapshots |
| **Combat** | death location and cause, encounter retry count, ability usage |
| **Content reach** | quests accepted/completed, areas visited, items acquired, verbs used |
| **Settings** | difficulty chosen, accessibility options enabled, remapping used |
| **Technical** | frame time percentiles, load durations, crash, hardware profile |

### 2.2 Event design rules

- **Stable event names and schemas.** Renaming an event breaks every historical comparison.
- **Version every event.** Add `schema_version`; a changed meaning under an unchanged name silently corrupts trend data.
- **Include the build fingerprint on every event.** Otherwise a regression cannot be attributed to a patch.
- **Never log personal data.** Use an opaque install identifier; log no names, no free text, no chat.
- **Respect consent before initialisation** (see the compliance reference §5.1).
- **Log both success and failure.** Only logging completions makes the funnel invisible.
- **Cap event volume.** A per-frame event is a cost problem and a noise problem.

---

## 3. KPI Definitions

Precise definitions matter because these numbers get compared across teams and time.

| Metric | Definition |
| :--- | :--- |
| **D1 / D7 / D30 retention** | Of the cohort installing on day 0, the share with a session on day 1 / 7 / 30. Cohort-based, never an aggregate ratio |
| **DAU / MAU** | Distinct players with a session in the last 1 / 30 days |
| **Stickiness** | DAU ÷ MAU. Roughly, how many days per month a player engages |
| **Median session length** | Median, not mean — a few 14-hour sessions distort the mean badly |
| **Crash-free session rate** | Sessions with no crash ÷ total sessions. **The single most important technical metric at launch** |
| **Completion rate** | Share of players reaching the credits |
| **Funnel conversion** | Share reaching step N+1 having reached step N |
| **Refund rate** | Refunds ÷ units. Rising refunds with stable reviews signals a technical problem |
| **Review velocity and ratio** | Reviews per day and positive share; drives storefront visibility directly |
| **ARPDAU** | Revenue ÷ DAU (monetised titles) |
| **Conversion to payer** | Paying players ÷ active players |

### 3.2 Reading the numbers

| Observation | Likely meaning |
| :--- | :--- |
| D1 low, D7 of survivors normal | Onboarding problem, not a game problem. Look at the tutorial funnel |
| Steep drop at one specific progression step | A difficulty spike or a broken step. Cross-reference retry counts |
| Long sessions, poor retention | Engaging but exhausting, or no natural stopping point |
| Completion rate very low with good reviews | Too long for its audience, or a late-game wall |
| Crash-free rate below ~99% | Stop feature work. This dominates reviews and refunds |
| Quest accepted 95%, completed 12% | A softlock, not difficulty (see `game-quest-narrative-architect`) |
| Refunds rising, review ratio stable | Technical or performance issue on a specific hardware profile |

**Compare against your own cohorts, not published benchmarks.** Retention and conversion vary by an order of magnitude across genres, platforms, and price points; an external benchmark is usually measuring a different kind of product.

---

## 4. Launch Runbook

| When | Action |
| :--- | :--- |
| **T−8 weeks** | Cert submitted. Day-one patch scope frozen. Store page final |
| **T−4 weeks** | Cert passed (or resubmitted). Review copies out. Analytics dashboards built and verified against a test build |
| **T−2 weeks** | Day-one patch in cert. Support channels and macros ready. Rollback procedure written and rehearsed |
| **T−1 week** | Server capacity load-tested at projected peak ×3 (if applicable). On-call rota published |
| **T−1 day** | Build staged and verified on every platform. Team briefed. Comms templates drafted for the likely failure cases |
| **T−0** | Release. Watch crash-free rate, review sentiment, refund rate, and any server error rate |
| **T+2 h** | First triage: is there a launch-blocking defect? |
| **T+24 h** | First hotfix decision. Public acknowledgement of any known issue |
| **T+1 week** | First content/balance patch based on telemetry, not on the loudest feedback |
| **T+1 month** | Post-mortem with data attached |

### 4.1 The first 48 hours

On most storefronts, launch-window performance determines algorithmic visibility for the entire lifetime of the product. Practical consequences:

- **Have engineers available**, not on holiday. The most valuable hotfix is the one shipped in the first day.
- **Respond publicly to known issues within hours.** An acknowledged bug generates far less review damage than a silent one.
- **Do not ship a risky fix into the launch window.** A hotfix that breaks something else during peak visibility is worse than the original defect.
- **Watch reviews for reproduction steps.** Players report bugs there rather than to support, and it is often the fastest signal for hardware-specific issues.

---

## 5. Patching and Hotfixes

### 5.1 The day-one patch is a planned deliverable

Certification takes weeks. Work continues during it. Every console title therefore ships with a day-one patch, and pretending otherwise means the fixes made during cert reach players late or not at all.

| Rule | Reason |
| :--- | :--- |
| Scope it before cert submission | Its content should be known, not discovered |
| It must also pass cert | Budget the time; a day-one patch that misses launch is not a day-one patch |
| The base build must be shippable alone | Some players play offline; the base build cannot depend on the patch to be functional |

### 5.2 Hotfix classification

| Class | Criteria | Path |
| :--- | :--- | :--- |
| **Remote config** | Balance values, feature flags, drop rates | No cert, minutes to deploy — **build this capability before launch** |
| **Server-side** | Backend logic, economy, matchmaking | No client cert |
| **Client hotfix** | Crash or progression blocker | Full cert on console; expedited channels exist but are neither guaranteed nor fast |
| **Content patch** | Features, content, larger balance work | Normal release cycle |

**Remote configuration is the highest-leverage pre-launch investment in this document.** The difference between "we changed the drop rate in ten minutes" and "we submitted a patch and waited three weeks" is one config service, built before it is needed.

### 5.3 Rollback

- **Know how to revert before you need to.** Storefront capabilities differ; some make reverting a published build hard or impossible.
- **Never ship a save-format change without a rollback path.** A patch that migrates saves forward and cannot be reverted turns a bad patch into permanent damage — players who load once cannot go back.
- **Version-gate save migrations behind a flag**, so a broken migration can be disabled server-side rather than patched.

That middle point is the most consequential item in this section: a reversible patch is a bad day, and an irreversible save migration is a support catastrophe.

---

## 6. Post-Launch Cadence

| Phase | Focus |
| :--- | :--- |
| **Week 1** | Stability only. Crashes, blockers, platform-specific failures |
| **Weeks 2–4** | Balance and quality of life driven by telemetry; the top few reported frustrations |
| **Months 2–3** | Content or feature updates; act on the retention cliffs the data revealed |
| **Ongoing** | Seasonal or content cadence if the model calls for it; otherwise long-tail maintenance |

**Resist feature work in week one.** Every hour spent on a requested feature while crash-free rate sits below 99% costs more in reviews and refunds than the feature earns. Stability first is not conservatism; it is the highest-return allocation available in that window.
