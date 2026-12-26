# Platform Certification & Compliance

The architectural requirements, the error paths where certification actually fails, the packaging and commerce surfaces teams forget, and the legal obligations that produce engineering work.

> **Scope note.** Platform requirement documents (Sony TRC, Microsoft XR, Nintendo Lotcheck guidelines) are confidential, versioned, and revised regularly. This reference covers **what to build for and what to test**, not the requirement text. Always work from the version bound to your target SDK.
>
> **Do not "read through" the requirements.** Convert them into a tracked matrix: one row per requirement, one named owner, one link to the evidence that it passes (a video, a log, a test case ID). A requirements document that has been read is not a document that has been satisfied, and at submission time you will be asked for the evidence, not the reading.
>
> **Legal note.** Nothing here is legal advice. Privacy, gambling, age rating, and accessibility law is jurisdiction-specific and changes. The engineering deliverable is the *capability* (a consent flow, a disclosure screen, a deletion path); the determination belongs to qualified counsel in each market.

---

## 1. Book the Cert Slots Before You Need Them

Certification is a queue with finite capacity, not a service that responds on demand.

| Fact | Consequence |
| :--- | :--- |
| Review turnaround is commonly **~5–10 business days per pass, per platform** — confirm yours with your account manager, as it varies by title, queue depth, and season | A single pass is two weeks of calendar with zero engineering throughput |
| **First submission failure is common** | Plan pass 1, a fix window, and a resubmission — three slots, not one |
| The day-one patch **needs its own cert pass** | Budget it as a separate submission with its own slot |
| Holiday and major-release windows congest the queue | Booking late can cost more than the review itself |

**Work backwards from the launch date, not forwards from today.** For an 8-week runway: submit at week 4–5, hold week 6–7 for a resubmission, lock the launch build at week 8. A plan that submits at week 8 has no failure budget and will slip publicly.

### 1.1 Pre-cert / preflight review

Platform holders and publishers commonly offer a **preliminary review** before formal submission — a preflight pass, a self-certification review, or a publisher QA gate. It is cheaper than a failed submission, it does not consume a formal attempt, and it surfaces the same class of findings.

**Book it as soon as you have a package worth reviewing, even an imperfect one.** Teams skip this because the build "isn't ready", which inverts the point: an early review of an unfinished build tells you which requirements you are structurally failing while there is still time to fix architecture.

### 1.2 Requirement waivers have their own lead time

Some requirements you will know in advance that you cannot meet. Waivers are negotiated, not granted on request, and the negotiation has a queue.

**Any waiver you need must be in flight by roughly the one-third mark of your runway, not the week before submission.** On an 8-week schedule that means week 3. A waiver requested at week 7 will not be resolved before your submission window closes, so you will submit knowing you fail — which spends a formal attempt to learn something you already knew.

Distinguish two kinds and track them separately:
- **Requirement waivers** — negotiated with the platform holder. Long lead time.
- **Internal bug waivers** — your own decision to ship a known S2. Recorded with a day-one patch commitment.

### 1.3 Write the submission package

**The reviewer is a person who has never played your game and has a limited number of hours.** If they cannot reach your late-game content, they will fail the submission — not because the content is broken, but because they could not verify it. This is a common first-submission failure and it has nothing to do with code quality.

Prepare, and treat as a deliverable with a named owner:

| Item | Why |
| :--- | :--- |
| **Release notes / what changed** | Focuses the review; on a resubmission, states exactly what was fixed |
| **Test accounts**, pre-provisioned with entitlements and DLC | Otherwise the reviewer cannot test purchase-gated content at all |
| **Unlock / debug walkthrough** — how to reach every area, every boss, the ending, every achievement | The single highest-value item. A cheat code, a level-select, or a fully-progressed save |
| **Fully-progressed save files** covering each act and each major branch | Faster and more reliable than asking a reviewer to play 30 hours |
| **Multiplayer test instructions** | How to force a match, what the minimum player count is, whether bots substitute |
| **Known-issue list with waiver references** | Pre-empts findings you have already dispositioned |
| **Content advisory notes** | Where the strongest content occurs, for rating verification |

A submission whose walkthrough is missing is a submission that will be reviewed only as far as the reviewer can get on their own.

---

## 2. Requirements That Are Architectural

These touch the application lifecycle, the save system, or the input layer. Retrofitting any of them at Release Candidate is a rewrite under deadline. **Build them at Alpha.**

### 2.1 The platform abstraction layer

**This is the single highest-leverage architectural decision in this document.** Accounts, entitlements, storefront, presence, achievements, cloud saves, and privileges all differ per platform. If gameplay code calls platform APIs directly — or worse, assumes one platform's model — then every new platform and every requirement change is a multi-week untangle through unrelated systems.

```
Gameplay / UI  ->  IPlatformServices  ->  PS5Services | XboxServices | SteamServices | NullServices
                   (accounts, entitlements, achievements,
                    cloud saves, privileges, storefront, presence)
```

`NullServices` matters more than it looks: it lets the whole game run in the editor with no SDK, which is where the team spends most of its time.

Symptoms that this is missing and needs to be fixed now: `#if PS5` inside a gameplay script; an achievement unlocked by calling a platform SDK from a combat class; a save path assembled from a string literal.

### 2.2 Suspend / resume — and Quick Resume separately

The console can suspend your process at any moment. On resume the game must continue correctly.

| Requirement | Implication |
| :--- | :--- |
| Resume without state loss | Never derive game logic from wall-clock deltas; use accumulated game time |
| Survive arbitrarily long suspension | An 8-hour suspend must not overflow a timer, expire a session, or lose progress |
| Nothing progresses while suspended | No timers, no combat, no autosave mid-write |
| Never be mid-file-write when suspended | Saves must be atomic and fast |
| Reacquire audio focus and graphics resources | Common cause of silent audio or a black screen after resume |

**Xbox Quick Resume is a distinct case and must be tested separately.** The title is restored from a snapshot that may be **days old**, potentially across a title update, a system update, an expired online session, or a changed date. A game that resumes correctly from a normal suspend can still fail here — expired tokens, a stale backend protocol version, or a licence check that no longer passes. Sony's rest mode has its own analogous behaviour. Test both explicitly, from a snapshot deliberately aged overnight.

### 2.3 Input device lifecycle

| Requirement | Implication |
| :--- | :--- |
| Disconnect mid-gameplay pauses immediately with a clear message | The pause path must be reachable from **every** state, including cutscenes and loading screens |
| Reconnect resumes correctly | Including a *different* controller than the one that disconnected |
| Multiple controllers, hot-swap, user reassignment | Input layer keyed to device identity, not "player 1" |
| Correct platform terminology and button glyphs | Per-platform asset and string sets |

**On glyphs and button semantics, check the current document rather than received wisdom.** The standard example used to be the confirm/cancel swap for Japanese PlayStation releases — and Sony standardised cross-as-confirm globally on PS5, which inverted the old advice. That reversal is precisely why the rule is "read the version bound to your SDK", not "remember what was true last generation".

### 2.4 Storage handling

| Requirement | Implication |
| :--- | :--- |
| Declare required save space accurately, check before writing | The save system must know its own maximum size |
| Storage full → graceful message, no corruption | The atomic write path must fail cleanly |
| Storage device removed mid-session (expansion card, external drive, M.2) | Detect, pause, message, recover |
| No writes outside the platform's sanctioned save location | Hardcoded paths are a rejection |
| Never write during shutdown notification | You will be terminated mid-write |

### 2.5 Account and privilege lifecycle

**The anti-pattern to look for right now: a global singleton holding "the signed-in user".** If your code has `CurrentUser.Instance` or equivalent, profile switching will fail certification, and fixing it means threading user identity through every system that reads a save, an entitlement, or a setting. Budget weeks, not days. User identity belongs in the platform abstraction layer (§2.1) and must be passed, never assumed.

**Entitlements must be re-checked at runtime, not only at boot.** A licence can be lost mid-session — the account signs out, a shared/family licence is claimed on another console, a subscription lapses, the network returns a revocation. A game that reads entitlements once at startup will happily keep serving DLC content the player no longer owns, which is both a cert finding and a commercial one. Re-check on resume, on sign-in change, and before granting access to gated content.

| Requirement | Implication |
| :--- | :--- |
| Sign-out or profile switch mid-game | Detect, return to a safe state, never write another user's save |
| **Entitlement/licence loss at runtime** | Detect and degrade gracefully; never crash, never silently continue |
| Multi-user / guest accounts | Correct save isolation |
| **Privilege checks** — multiplayer, communication, UGC visibility, purchasing | Query the platform each time; never cache a privilege across a user change |
| Parental controls and restrictions | Consult the platform API before exposing chat, UGC, or purchase surfaces |
| Offline play with deferred sync | Achievements earned offline unlock locally and sync later, exactly once |

Privilege denial is a frequently-missed path: a child account with communication disabled must not merely hide the chat UI, it must not initiate the underlying service call.

### 2.6 Achievements / trophies

| Requirement | Implication |
| :--- | :--- |
| Unlock exactly once, never re-fire | Idempotent logic tied to persistent state, not to an event |
| Work offline, sync on reconnect | Local ledger of pending unlocks |
| **Metadata matches the submitted service configuration exactly** | Names, descriptions, icons, and IDs are configured on the platform *and* in the build; a mismatch is a rejection |
| Every entry obtainable in the shipped build | Cross-check against cut content — an unobtainable trophy is a public, embarrassing launch failure |

---

## 3. The Error-Path Matrix

**Certification does not fail in normal play. It fails in error paths.** Normal play is what the team tests all day; these are not. Enumerate them, assign owners, capture evidence.

| Path | Test |
| :--- | :--- |
| Suspend / resume | Short, and overnight |
| Quick Resume / rest mode | From a snapshot aged over a day, across a title update |
| Constrained mode / dashboard swap-out | Title backgrounded with reduced resources; audio and input must behave |
| Entitlement or licence lost mid-session | Shared licence claimed elsewhere, subscription lapse, revocation |
| Controller disconnect | From gameplay, cutscene, loading screen, menu, and pause |
| Controller reconnect | Same controller, and a different one |
| User sign-out mid-game | Mid-combat and mid-save |
| User switch mid-game | Including to a user with different privileges |
| Privilege denied | Multiplayer, chat, UGC, purchase — each independently |
| Parental controls active | Every restricted surface |
| Network loss | Mid-match, mid-purchase, mid-cloud-sync, mid-achievement-unlock |
| Backend unavailable | Platform service down, and your own backend down |
| Storage full | On save, on install, on patch |
| Storage device removed | Mid-session and mid-write |
| Save absent / corrupted / from a newer build | Each handled distinctly |
| Disc eject (physical SKU) | Mid-gameplay |
| System update prompt | Mid-session |
| Date/time changed by the user | Any time-gated content must not break or be exploitable |
| Extended idle | Screensaver, dashboard snap, controller sleep |

---

## 4. Packaging, Install and Patch

Routinely forgotten because it is nobody's feature, and routinely a rejection or a launch-day disaster.

| Item | Requirement |
| :--- | :--- |
| **Install size** | Within any contractual or platform limit; measured, not estimated |
| **Patch size** | Delta patching configured. A full-download "patch" on every update is a real complaint and sometimes a violation |
| **Chunking / progressive download** | If the game advertises play-before-full-install, the chunk order must be verified: the playable slice must actually be in chunk 0 |
| **Xbox Smart Delivery** | Correct per-generation asset selection, verified on each target device |
| **Cross-gen packages** | Each SKU launches, saves, and (if promised) transfers saves |
| **Day-one patch** | Base build must be **fully playable alone** — offline players never receive the patch |
| **Localisation packs** | If languages ship as separate downloads, verify each in isolation |

**Verify the base build without the patch.** Teams test the patched build because that is what they have installed, and ship a base build nobody has played since the branch was cut.

---

## 5. Commerce and Service Configuration

Configured in a web portal rather than in code, so it escapes code review and CI entirely. **Verify in the production environment, not the sandbox** — sandbox and retail configurations diverge, and the divergence surfaces on launch day.

- [ ] Product IDs in the build match the store configuration exactly
- [ ] Entitlement checks work for a purchased account, an unentitled account, and a shared/family account
- [ ] DLC, season pass, and preorder-bonus SKUs each grant the right content
- [ ] Upgrade SKUs (standard → deluxe, cross-gen) grant correctly and are not double-grantable
- [ ] Trophy / achievement service config published and matching the build
- [ ] Cloud save configuration: quota, file list, and conflict behaviour
- [ ] Price and availability set per territory
- [ ] Age rating attached per territory
- [ ] Store metadata, capsule art, and screenshots at required specifications
- [ ] Refund-relevant content gating behaves correctly

---

## 6. Test on Retail-Mode Packages, on Devkits and Test Kits

**Run the full compliance pass on the package you intend to submit.** A development build differs from a retail package in exactly the areas certification probes: signing, entitlement enforcement, storage paths, privilege behaviour, telemetry endpoints, and optimisation level.

| Practice | Reason |
| :--- | :--- |
| Retail-mode / submission-configuration packages | Dev builds bypass the checks under test |
| **Test kits, not only devkits** | Test kits behave like retail hardware; devkits have elevated permissions and more memory |
| Run the platform's own validation/submission tooling on **every** build | Both major platforms provide automated validators. They catch a meaningful share of failures in minutes, for free, and teams routinely run them once at the end instead of continuously |
| Both platforms, every pass | A fix for one platform can regress the other |
| **Every declared locale** | See below |

### 6.1 Localised builds fail checks the English build passes

This is its own rejection category and it is under-tested because the team plays in English.

Failure modes: truncation and overlap at longer string lengths; missing font glyphs falling back to boxes; incorrect platform terminology in a translated string; a translated error message that no longer matches the required wording; text baked into a texture that was never localised; and locale-specific rating or legal screens.

**Cut a language you cannot finish rather than shipping it partial.** An incomplete declared language is a rejection; an undeclared language is simply absent.

---

## 7. Rejection Cause Categories

Ranked roughly by how often they bite, from publicly discussed developer experience:

1. **Crashes and hangs in error paths** rather than in normal play
2. **Account and privilege handling** — sign-out, user switch, multi-user, privilege denial
3. **Achievement/trophy metadata mismatch** or unobtainable entries
4. **Suspend/resume and Quick Resume** state loss or corruption
5. **Terminology, wording, and button prompts** — including in error strings and UI a player rarely sees
6. **Save data** — no corruption handling, wrong declared size, writing during shutdown
7. **Missing or incorrect legal, rating, or attribution screens**
8. **Localised builds** failing checks the English build passes
9. **Loading feedback** — no progress indication within the platform's threshold
10. **Performance claims** — an advertised mode that does not hold its stated frame rate or resolution

---

## 8. Age Ratings

| Body | Region | Notes |
| :--- | :--- | :--- |
| **IARC** | Many digital storefronts globally | One questionnaire generates multiple regional ratings; the efficient route for digital-only |
| **ESRB** | US / Canada | Physical release and some contexts require direct submission |
| **PEGI** | Most of Europe | |
| **USK** | Germany | Stricter content considerations; plan for a possible market-specific variant |
| **CERO** | Japan | |
| **ACB** | Australia | Historically strict on drug use and certain content |
| **GRAC** | South Korea | |

- **Submit at Beta**, with content you know is final. Footage capture and questionnaire turnaround is measured in weeks, and a higher-than-expected rating discovered at RC leaves no options.
- **Answer accurately.** Misdeclaration risks re-rating, which is worse than a higher rating.
- A rating change after submission may require **re-submission**, including platform cert.
- **Post-launch content can alter a rating** — adding randomised paid items or UGC to a rated title is a re-rating event.
- **UGC and open chat** materially affect ratings and often require moderation commitments.

---

## 9. Monetisation Law

Changes faster than any other area here and varies sharply by market. Treat this as a map of where obligations exist; route specifics to counsel.

| Area | Obligation category | Engineering deliverable |
| :--- | :--- | :--- |
| **Randomised paid items** | Several jurisdictions require probability disclosure; some restrict or prohibit paid random items; Apple and Google independently require odds disclosure | In-client odds display driven by **the same data the drop system uses** — never a hand-maintained duplicate |
| **Minor protection** | Some markets impose spending caps, playtime limits, or identity verification for minors | Age-aware account state with **server-side** enforcement |
| **Pity / guarantee mechanics** | Where disclosed, must match actual behaviour | Server-authoritative pity counters |
| **Price display** | Local currency, tax-inclusive where required | Store integration, never hardcoded prices |
| **Subscriptions** | Renewal disclosure and cancellation requirements | Clear terms, accessible cancellation |
| **Advertising to children** | Restricted or prohibited depending on audience | Age-gated ad SDK configuration |

**Architectural consequence:** if there is any chance of shipping randomised paid content, make drop tables **server-authoritative and introspectable** from the start. A client-side gacha with hardcoded odds cannot produce a trustworthy disclosure, cannot be audited, and cannot be corrected without a patch.

---

## 10. Privacy and Data Protection

| Regime | Scope | Core engineering requirements |
| :--- | :--- | :--- |
| **GDPR** | EU/EEA | Lawful basis per purpose; consent for non-essential processing; access, deletion, portability; processor agreements; breach notification |
| **KVKK** | Turkey | Structurally similar to GDPR; explicit consent, cross-border transfer restrictions, controller registration obligations for in-scope controllers |
| **COPPA** | US, under 13 | Verifiable parental consent; no behavioural advertising; strict minimisation |
| **UK Age Appropriate Design Code** | UK, services likely accessed by children | High-privacy defaults, no nudge toward weaker settings |
| **CCPA / CPRA** | California | Disclosure, opt-out of sale/sharing, deletion |

In the codebase:

- **Analytics off until consent, where consent is required.** An SDK initialising in `Awake` has already processed the data before the dialog appeared.
- **Every stored field needs a documented purpose and retention period.** Build the inventory as you add fields.
- **Deletion must be implemented**, including backups and analytics warehouses — not just an account flag.
- **Region detection is a design decision.** Store region, device locale, and IP give different answers; choose one, document it, apply the strictest applicable default when uncertain.
- **Children's products default to the strictest configuration**, not a toggle.
- **Do not collect what you do not need.** Every field is compliance surface and breach exposure.

---

## 11. Accessibility

Accessibility has moved from a quality concern to a regulatory one in several markets — European accessibility legislation and US requirements covering in-game communication features are the prominent examples. Applicability depends on company size, market, and feature set, and thresholds have changed; **verify current applicability for your case.**

Regardless of legal status, platform expectations are now concrete: full input remapping with no hardcoded exclusions; subtitles with speaker attribution, scalable size, and a background option; no gameplay-critical information by colour alone; independent audio channel volumes including a mono downmix; assist options that do not gate content behind reflex; and text scaling legible at typical viewing distance.

Implementation detail is in `game-design-architect` → `edge_cases_and_accessibility.md`. **The scheduling point belongs here: these features touch input, UI layout, and audio routing, so they are architectural.** Added at Beta they are expensive and shallow.

---

## 12. Pre-Submission Checklist

**Build identity**
- [ ] Version and build number increment; number never reused
- [ ] Fingerprint visible in-game and present in logs, crash reports, and saves
- [ ] Symbols archived and retained for this exact build

**Stability**
- [ ] Crash-free session rate above your submission gate (**≥ 99.5%** is a common bar) measured on retail-mode builds
- [ ] 24 h idle soak in menu and in gameplay
- [ ] 8 h suspend/resume, plus an overnight-aged Quick Resume
- [ ] 500 level-load cycles, flat memory curve
- [ ] 1,000 save/load cycles, no corruption
- [ ] Zero S1 bugs; every S2 carries a written waiver and a day-one patch commitment

**Platform**
- [ ] Requirement matrix complete: every row owned, every row evidenced, document version recorded
- [ ] Platform validation tooling green on the submission package, both platforms
- [ ] Full error-path matrix (§3) executed on **retail-mode packages on test kits**
- [ ] Every achievement/trophy verified obtainable, metadata matching service config
- [ ] Terminology and glyph pass per platform
- [ ] Declared performance modes verified against their claims
- [ ] Packaging verified: install size, patch size, chunk order, Smart Delivery
- [ ] **Base build verified playable without the day-one patch**

**Commerce**
- [ ] §5 checklist complete in the **production** environment

**Content and legal**
- [ ] All declared languages complete; in-game LQA pass per locale
- [ ] Age rating obtained and displayed as required per territory
- [ ] Licences, attributions, and credits present and accurate
- [ ] Privacy policy and consent flows live and reachable
- [ ] Randomised-item odds disclosure matches live drop data
- [ ] Save data size declaration matches measured maximum

**Submission**
- [ ] Pre-cert / preflight review completed and findings addressed
- [ ] Requirement waivers resolved, not merely requested
- [ ] **Submission package written** (§1.3): release notes, entitled test accounts, unlock walkthrough, progressed saves, MP instructions, known issues
- [ ] Cert slots booked for pass 1 **and** a resubmission, both platforms
- [ ] Day-one patch scoped, its content known, its own cert slot booked
- [ ] Rollback plan written and rehearsed
