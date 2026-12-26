# Build Pipeline & Version Control

Version control for binary assets, CI/CD for game engines, build determinism, symbol archiving, and crash reporting.

---

## 1. Version Control: The Decision You Cannot Undo

Game repositories are dominated by large binary files. Git was designed for text and behaves badly on binaries: it stores a **complete copy of every version** (no useful delta compression), so a 200 MB source FBX revised 40 times is 8 GB of history that every clone downloads forever.

### 1.1 Decision table

| Option | Team size | Repo size | Best when |
| :--- | :--- | :--- | :--- |
| **Git + LFS** | 1–15 | < 100 GB | Programmer-heavy team, already fluent in Git, existing GitHub/GitLab CI |
| **Perforce (Helix Core)** | 10+ | Any, TB-scale routine | Artist-heavy team, exclusive file locking essential, industry-standard tooling |
| **Unity Version Control** (ex-Plastic) | 5–30 | < 1 TB | Unity-centric team wanting locking without Perforce administration |

**The single deciding question: how many people touch binary assets that cannot be merged?** A `.fbx`, `.psd`, `.uasset`, or `.wav` has no meaningful three-way merge. Two artists editing one file means one of them loses work. Perforce's exclusive checkout prevents that at the source; Git LFS's locking is functional but weaker in practice and less familiar to artists.

**Migration is effectively one-way.** Converting a multi-hundred-GB history between systems is a specialist project. Decide at project start with the team's five-year composition in mind, not its current one.

### 1.2 Git LFS configuration

```gitattributes
# .gitattributes -- must exist BEFORE the first binary commit.
# Files committed before this file are in Git history permanently; adding LFS
# later does not retroactively remove them, and a history rewrite invalidates
# every clone on the team.

# 3D and animation
*.fbx   filter=lfs diff=lfs merge=lfs -text lockable
*.blend filter=lfs diff=lfs merge=lfs -text lockable
*.obj   filter=lfs diff=lfs merge=lfs -text
# Textures
*.png   filter=lfs diff=lfs merge=lfs -text
*.tga   filter=lfs diff=lfs merge=lfs -text
*.psd   filter=lfs diff=lfs merge=lfs -text lockable
*.exr   filter=lfs diff=lfs merge=lfs -text
# Audio and video
*.wav   filter=lfs diff=lfs merge=lfs -text
*.ogg   filter=lfs diff=lfs merge=lfs -text
*.mp4   filter=lfs diff=lfs merge=lfs -text
# Unreal
*.uasset filter=lfs diff=lfs merge=lfs -text lockable
*.umap   filter=lfs diff=lfs merge=lfs -text lockable

# Unity: keep scenes and prefabs as TEXT so they can be merged with
# UnityYAMLMerge. Putting them in LFS makes every scene edit an unmergeable
# conflict, which is far more costly than their storage.
*.unity  text merge=unityyamlmerge eol=lf
*.prefab text merge=unityyamlmerge eol=lf
*.asset  text merge=unityyamlmerge eol=lf
*.meta   text eol=lf
```

The `lockable` attribute is what makes LFS viable for artists: `git lfs lock Assets/Art/hero.fbx` makes the file read-only for everyone else until released.

### 1.3 Unity project settings that are version control decisions

| Setting | Value | Why |
| :--- | :--- | :--- |
| Editor → Asset Serialization | **Force Text** | Binary scenes and prefabs cannot be diffed or merged at all |
| Editor → Version Control Mode | **Visible Meta Files** | `.meta` files carry the GUID; a missing one silently reassigns references |
| Smart Merge (`mergetool`) | `UnityYAMLMerge` | Unity's own semantic merge for scenes and prefabs |

**Never `.gitignore` `.meta` files.** A lost `.meta` regenerates with a new GUID, which breaks every reference to that asset across the project. The symptom is a scene full of missing references after a pull, and the cause is invisible.

---

## 2. CI/CD for Game Engines

Game CI differs from web CI in ways that break naive setups:

| Difference | Consequence |
| :--- | :--- |
| Builds need the engine + platform SDKs installed | Ephemeral containers are impractical; use persistent, imaged agents |
| Console SDKs are licensed and NDA'd | Those agents cannot be public cloud runners; they are physical or private machines |
| Build times are 20 minutes to several hours | Per-commit full builds are infeasible; tier your triggers |
| Asset import/cook caches are enormous but essential | Agents must persist the cache between runs, or every build is a cold build |
| Artifacts are multi-GB | Retention policy is a budget line, not an afterthought |

### 2.1 Trigger tiers

| Trigger | Runs | Duration target |
| :--- | :--- | :--- |
| Every commit | Compile, unit tests, data validation, quest graph validator, lint | < 10 min |
| Every merge to main | Full editor build + boot smoke test + perf capture on the primary platform | < 45 min |
| Nightly | All platforms, monkey tests, soak start, full regression suite | Overnight |
| Weekly | Full clean build from scratch on every platform | Whatever it takes |

**The weekly clean build is not optional.** Incremental builds mask a whole class of defects: missing files that exist only in a stale cache, broken asset references that resolve from a local library, and dependencies on artefacts nobody commits. Discovering these during cert is a known, avoidable disaster.

### 2.2 Caching that actually matters

| Cache | Effect |
| :--- | :--- |
| Unity `Library/` (or Unreal `DerivedDataCache`) | Largest single win. Cold import of a large project is hours |
| Unity Accelerator / Unreal shared DDC | Team-wide; new machines and CI agents warm up in minutes |
| Shader cache | Shader compilation dominates cook time on many projects |
| Package/NuGet cache | Minor but free |

---

## 3. Branching for Binary Assets

Long-lived feature branches are cheap in text and expensive in binaries: every unmergeable asset diverges, and the merge is a manual reconciliation.

**Recommended: trunk-based development with feature flags.**

```
main            <- always buildable, always shippable-ish
 ├── short-lived branches (< 3 days), merged behind a feature flag
 └── release/1.0  <- cut at content lock; only cherry-picked fixes
```

| Rule | Reason |
| :--- | :--- |
| Branch lifetime under ~3 days | Binary divergence grows with time and cannot be automatically resolved |
| New features behind a flag on main | Removes the need for long branches entirely |
| Release branch cut at content lock | Lets main continue while the release stabilises |
| Cherry-pick to release, never merge back wholesale | Keeps the release branch minimal and auditable |
| Lock binary assets before editing, always | The only actual protection against lost work |

**Do not use GitFlow for a game.** Its long-lived `develop` and release branches assume mergeable content. The overhead lands entirely on the artists, who did not choose it and cannot resolve its conflicts.

---

## 4. Build Identity and Determinism

Every build must be identifiable from inside itself. A crash report from an unidentifiable build is unactionable.

```csharp
/// <summary>
/// Generated at build time. Never hand-edited, never committed with real values
/// (a stale committed value is worse than none -- it misattributes crashes).
/// </summary>
public static class BuildInfo {
    public const string Version    = "1.0.3";       // semantic version
    public const int    BuildNumber = 4172;         // monotonic CI counter
    public const string GitSha      = "a3f9c21";    // exact source revision
    public const string BuildDate   = "2026-08-20T14:22:00Z";
    public const string Branch      = "release/1.0";
    public const string Platform    = "PS5";
    public const bool   IsDevelopment = false;

    public static string Fingerprint => $"{Version}+{BuildNumber}.{GitSha}";
}
```

| Requirement | Reason |
| :--- | :--- |
| Display the fingerprint in the pause menu and main menu corner | Testers report it without being asked |
| Include it in every crash report and log file | Correlation is impossible without it |
| Include it in save files | Identifies which build wrote a corrupt save |
| Monotonic build number | Platform stores reject non-increasing build numbers |
| Never reuse a build number | Two builds with one number is an unresolvable ambiguity |

---

## 5. Symbols and Crash Reporting

### 5.1 Archive symbols for every build you distribute

A stripped release build produces crash addresses, not stack traces. **Symbol files (`.pdb`, `.dSYM`, `.sym`, IL2CPP `LineNumberMappings`) must be archived at build time and retained for the life of the build**, keyed by build fingerprint.

Symbols are not reproducible after the fact: rebuilding the same source with the same toolchain does not reliably produce byte-identical symbols, so a lost symbol file means every crash from that build is permanently unreadable. This is discovered, always, on the day of the first serious launch crash.

Retention: keep symbols for every build that ever reached a player, forever. They are small relative to the artefacts.

### 5.2 Crash reporting requirements

| Field | Purpose |
| :--- | :--- |
| Build fingerprint | Which build |
| Symbolized stack trace | Where |
| Platform, OS version, GPU, driver version | Driver-specific crashes are extremely common |
| Free RAM / VRAM at crash | Distinguishes OOM from logic errors |
| Last N log lines | Context |
| Playtime and current scene | Reproduction hints |
| **Aggregation key** | Groups identical crashes so 40,000 reports become 12 issues |

Without the aggregation key, a launch-day crash spike is an unreadable flood. With it, the top three issues are obvious within an hour.

### 5.3 Player-facing crash handling

- Never a bare engine crash dialog. Show your own message with a support reference code.
- Ask consent before uploading a report if it may contain user data; on consoles, use the platform's own crash channel.
- **Attempt an emergency save to a separate slot on crash**, never over the primary save.

---

## 6. Artifact Retention

| Artifact | Retention |
| :--- | :--- |
| Per-commit CI logs | 30 days |
| Development builds | 14 days |
| Nightly builds | 90 days |
| Milestone builds (Alpha, Beta, RC) | Forever |
| Submitted / released builds | **Forever** |
| Symbols for any distributed build | **Forever** |
| Perf capture data | 1 year (trend analysis) |

Multi-GB artefacts on a short retention are a real cost saving; symbols and released builds are not where to economise.

---

## 7. Secrets

| Secret | Handling |
| :--- | :--- |
| Signing keys / certificates | CI secret store or an HSM. **Never in the repository**, including history |
| Platform publisher credentials | Restricted to release agents, scoped per platform |
| Save integrity key | Injected at build time, rotatable per release (see `game-tech-architect` → `save_load_and_data_persistence.md`) |
| Analytics / crash reporting keys | Separate keys for development and production, so test traffic never pollutes live metrics |
| Store API tokens | Least privilege; a token that can only upload cannot delete a live build |

**A key committed to Git is compromised permanently**, even after a force-push — it exists in every clone and in provider caches. Rotate it; do not attempt to erase it.

---

## 8. Two Architectural Risks That Surface Late

Both of these look like bugs at Beta and are actually missing architecture. Neither has a quick fix, so both belong on the Alpha checklist.

### 8.1 Memory headroom and fragmentation policy

**Most unexplained late-Beta crashes are memory.** Content grows monotonically through production, consoles have a hard ceiling with no swap, and the failure mode is not a clean out-of-memory error — it is an allocation failure in an unrelated system, or a crash that only reproduces after 40 minutes in one level.

| Practice | Why |
| :--- | :--- |
| Per-subsystem memory budget, tracked per build like frame time | Otherwise there is no owner when the total is exceeded |
| **Reserve 10–15% headroom against the platform ceiling** | Fragmentation and platform overhead consume real space; a build at 99% is a build that crashes on some machines |
| Fragmentation policy: pools and arenas for churn-heavy allocations | Long sessions fragment the heap until a large contiguous allocation fails despite adequate free total |
| Track peak, not average, per level and per transition | Level transitions are the peak: old and new content coexist briefly |
| Automated memory capture in the nightly soak | The 500-level-load soak is where fragmentation shows |

Object pooling (see `game-tech-architect` → `design_patterns_bible.md`) is the practical mechanism, and the pool **ceiling** is what makes it a fragmentation control rather than an unbounded leak.

### 8.2 Backend and save protocol version compatibility

The moment you ship a patch, **patched and unpatched clients coexist** — players who have not updated, players on a console mid-download, players offline. If your protocol has no version negotiation, the patch partitions your player base or breaks the unpatched ones.

| Surface | Requirement |
| :--- | :--- |
| Client ↔ backend protocol | Version in the handshake; server supports N and N−1 at minimum; a clear "update required" path rather than an opaque failure |
| Multiplayer matchmaking | Never match incompatible protocol versions; say so instead of failing the connection |
| Save format | Forward migration implemented, and **newer-than-build saves refused, not corrupted** |
| Cross-progression | The same account on two platforms may be on two versions |
| Remote config schema | An old client must tolerate unknown keys rather than crash on them |

That last row is the cheapest and most-missed: a config service that adds a field and crashes every client that predates it has turned a safe hotfix mechanism into an outage.

---

## 9. Build Time Budget

Build time is a compounding tax on iteration.

| Build | Target | Consequence of exceeding |
| :--- | :--- | :--- |
| Script-only compile (editor) | < 15 s | Above ~30 s, programmers stop testing small changes |
| Full editor build | < 10 min | Above 20 min, CI stops gating merges effectively |
| Platform package | < 45 min | Above 90 min, nightly-only, and iteration on platform-specific bugs collapses |
| Clean build from scratch | < 4 h | Above that, the weekly clean build gets skipped, which defeats its purpose |

Measure and trend these. Build time degrades gradually and is only ever noticed after it has become the team's largest single source of lost time.
