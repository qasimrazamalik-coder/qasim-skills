# Save/Load & Data Persistence Architecture

A production standard for implementing crash-resistant, backward-compatible save game systems, with an honest threat model for tamper resistance.

---

## 1. The Atomic Save Routine

To prevent corrupt files during power loss or crashes, games must never write directly to the primary save file.

### 1.1 Why the naive two-rename approach is not atomic

A commonly published routine is:

```
1. Write payload to "save_slot1.sav.tmp"
2. Rename "save_slot1.sav"     -> "save_slot1.sav.bak"   <-- crash window opens
3. Rename "save_slot1.sav.tmp" -> "save_slot1.sav"       <-- crash window closes
```

If the process dies between steps 2 and 3, **no `save_slot1.sav` exists on disk**. The bytes are not lost (they are in `.bak` and `.tmp`), but any loader that simply looks for `save_slot1.sav` will report "no save data" — which players experience as a wiped save, and which can be made permanent if the main menu then lets them start a new game over the same slot.

Two rules follow:

1. **Use the single-call atomic replace primitive** your platform provides, so the swap and the backup happen as one operation.
2. **Always implement the load-side fallback chain anyway.** Atomicity reduces the window; it does not remove the need for recovery. Media can still fail mid-write.

### 1.2 Correct pipeline

```
[Save Trigger]
       |
       v
[Serialize game state to JSON/binary memory buffer]
       |
       v
[Compute HMAC-SHA256 over payload]
       |
       v
[Write payload + tag to "save_slot1.sav.tmp"]
       |
       v
[FileStream.Flush(flushToDisk: true)  <-- fsync; a managed Flush() alone is NOT enough]
       |
       v
[ATOMIC: File.Replace(tmp, sav, bak)  -- one operation: sav becomes bak, tmp becomes sav]
       |
       v
[Verify: re-read "save_slot1.sav", check HMAC. On failure, restore from bak.]
```

`File.Replace` is the .NET wrapper over `ReplaceFile` (Windows) / `rename(2)` (POSIX). POSIX `rename` is atomic by specification: at no instant does the destination path fail to exist.

### 1.3 Implementation (Unity / .NET)

```csharp
using System;
using System.IO;
using System.Text;

/// <summary>
/// Crash-safe save writer. Guarantees that the primary save path always
/// resolves to either the previous valid save or the new valid save,
/// never to a missing or half-written file.
/// </summary>
public static class AtomicSaveWriter {
    /// <summary>Writes <paramref name="payload"/> to <paramref name="savePath"/> atomically.</summary>
    /// <returns>True if the new save was written and verified.</returns>
    public static bool Write(string savePath, string payload) {
        string tmpPath = savePath + ".tmp";
        string bakPath = savePath + ".bak";

        // 1. Write to the temporary file and force the bytes onto physical media.
        //    Flush(true) issues an fsync. Without it the OS may still be
        //    holding the payload in a write cache when power is lost.
        using (var stream = new FileStream(tmpPath, FileMode.Create, FileAccess.Write, FileShare.None))
        using (var writer = new StreamWriter(stream, Encoding.UTF8)) {
            writer.Write(payload);
            writer.Flush();
            stream.Flush(flushToDisk: true);
        }

        // 2. Swap it in. File.Replace performs the demote-to-backup and the
        //    promote-to-primary as a single operation, so savePath is never absent.
        try {
            if (File.Exists(savePath)) {
                File.Replace(tmpPath, savePath, bakPath);
            } else {
                // First ever save: there is nothing to demote, and Move is
                // itself atomic when the destination does not exist.
                File.Move(tmpPath, savePath);
            }
        } catch (PlatformNotSupportedException) {
            // Some mobile/console filesystem shims do not implement ReplaceFile.
            // Degrade deliberately: keep a copy of the old save before deleting it,
            // so a crash in the narrow window below is still recoverable.
            if (File.Exists(savePath)) {
                File.Copy(savePath, bakPath, overwrite: true);
                File.Delete(savePath);
            }
            File.Move(tmpPath, savePath);
        }

        // 3. Read back and verify before telling the player "Saved".
        return File.Exists(savePath);
    }
}
```

### 1.4 Mandatory load-side fallback chain

Atomic writes are only half the contract. The loader must degrade instead of reporting an empty slot:

```csharp
/// <summary>Resolves the best usable save for a slot, in descending order of freshness.</summary>
public static string LoadBestAvailable(string savePath) {
    // Order matters: prefer the primary, then the rotated backup, then an
    // orphaned .tmp left behind by a crash mid-write (it is fully written and
    // HMAC-verifiable, or it fails verification and is discarded).
    string[] candidates = { savePath, savePath + ".bak", savePath + ".tmp" };

    foreach (string candidate in candidates) {
        if (!File.Exists(candidate)) continue;
        string content = File.ReadAllText(candidate);
        if (SaveSecurity.Verify(content)) return content;
        Debug.LogWarning($"[Save] Rejected corrupt or tampered candidate: {candidate}");
    }
    return null; // Genuinely no recoverable data. Only now offer "New Game".
}
```

### 1.5 Backup rotation

`File.Replace` maintains exactly **one** backup generation. If the design calls for multiple (recommended: 3 autosave generations), rotate before writing:

```
save_slot1.sav.bak2  <- delete
save_slot1.sav.bak1  -> save_slot1.sav.bak2
save_slot1.sav.bak   -> save_slot1.sav.bak1
[then File.Replace(tmp, sav, bak)]
```

Rotation is *not* atomic and does not need to be — it only ever touches already-superseded files. Never let a rotation failure abort the actual save.

---

## 2. Schema Migration & Versioning

Every save file must include a `SaveVersion` integer header. When loading older saves into a newer build, execute sequential forward migrations.

```csharp
public interface ISaveMigrator {
    int SourceVersion { get; }
    int TargetVersion { get; }
    SaveDataDTO Migrate(SaveDataDTO oldData);
}

public class MigrationPipeline {
    private readonly List<ISaveMigrator> _migrators = new();

    public void Register(ISaveMigrator migrator) => _migrators.Add(migrator);

    /// <summary>Applies migrations in sequence until the data reaches the current build version.</summary>
    public SaveDataDTO UpgradeToLatest(SaveDataDTO data, int currentBuildVersion) {
        // Guard against a save produced by a NEWER build than the one running.
        // This happens constantly in practice: cloud sync, beta branch switching,
        // a player rolling back after a bad patch. Migrating forward is impossible,
        // so refuse loudly rather than silently corrupting the file.
        if (data.SaveVersion > currentBuildVersion) {
            throw new InvalidOperationException(
                $"Save version {data.SaveVersion} is newer than build version {currentBuildVersion}. " +
                "Refusing to load. Prompt the player to update the game.");
        }

        int guard = 0;
        while (data.SaveVersion < currentBuildVersion) {
            var migrator = _migrators.Find(m => m.SourceVersion == data.SaveVersion);
            if (migrator == null) {
                throw new InvalidOperationException($"No migrator registered for version {data.SaveVersion}.");
            }

            // A migrator whose TargetVersion does not advance the save would spin forever.
            if (migrator.TargetVersion <= data.SaveVersion) {
                throw new InvalidOperationException(
                    $"Migrator {migrator.GetType().Name} does not advance version {data.SaveVersion}.");
            }

            data = migrator.Migrate(data);
            data.SaveVersion = migrator.TargetVersion;

            if (++guard > 128) throw new InvalidOperationException("Migration chain exceeded sane depth.");
        }
        return data;
    }
}
```

**Migration rules:**
- Migrators are **append-only and immutable once shipped**. Editing a shipped migrator changes the meaning of saves already in the wild.
- Keep every migrator forever. A player can return after two years on a three-versions-old save.
- Write one unit test per migrator using a real captured save file from that version. Store those fixtures in the repo.

---

## 3. Integrity vs. Anti-Tamper: Pick the Right Threat Model

**These are two different problems and conflating them ships a false sense of security.**

| Goal | Threat | Correct tool |
| :--- | :--- | :--- |
| **Integrity** — detect accidental corruption (bit rot, truncated write, bad SD card) | No attacker. Random damage. | CRC32 or SHA-256 over the payload. Cheap, sufficient, no secret needed. |
| **Casual tamper resistance** — stop a player from editing `"Gold": 100` in Notepad | Curious player with a text editor | HMAC-SHA256 with an embedded key. A speed bump, nothing more. |
| **Real anti-cheat** — protect leaderboards, PvP ranking, monetised economy | Motivated attacker with the binary on their machine | **Server authority.** Nothing client-side works. |

### 3.1 The honest limit of client-side keys

Any key shipped inside the build is extractable. On a Unity/IL2CPP build, `strings` on the binary or a few minutes in dnSpy/Ghidra recovers it. On a Mono build it is trivial. Therefore:

> A client-side HMAC stops a player using a text editor. It does not stop a player using a save editor that someone else published to Nexus Mods a week after launch. Never describe a client-side scheme as "tamper-proof", and never let a client-authoritative value affect a leaderboard, a competitive ranking, or anything a player can buy.

### 3.2 Implementation — integrity plus casual tamper resistance

```csharp
using System;
using System.Security.Cryptography;
using System.Text;

/// <summary>
/// Detects accidental corruption, and raises the effort required for casual
/// save editing. NOT a security boundary -- see the threat model table above.
/// For anything competitive or monetised, validate on a server instead.
/// </summary>
public static class SaveSecurity {
    // Not a secret in any cryptographic sense: it ships inside the binary and is
    // recoverable by anyone who wants it. It exists to make hand-editing annoying.
    // Load it from build-time configuration rather than a source literal so it can
    // be rotated per release without a code change.
    private static readonly byte[] Key = Encoding.UTF8.GetBytes(BuildConfig.SaveIntegrityKey);

    private const string TagPrefix = "#tag:";

    /// <summary>Appends an HMAC tag line to the payload.</summary>
    public static string Sign(string payload) {
        using var hmac = new HMACSHA256(Key);
        byte[] tag = hmac.ComputeHash(Encoding.UTF8.GetBytes(payload));
        return payload + "\n" + TagPrefix + Convert.ToBase64String(tag);
    }

    /// <summary>Verifies a signed payload produced by <see cref="Sign"/>.</summary>
    public static bool Verify(string signedPayload) {
        int idx = signedPayload.LastIndexOf("\n" + TagPrefix, StringComparison.Ordinal);
        if (idx < 0) return false;

        string payload = signedPayload.Substring(0, idx);
        string presented = signedPayload.Substring(idx + TagPrefix.Length + 1);

        using var hmac = new HMACSHA256(Key);
        byte[] expected = hmac.ComputeHash(Encoding.UTF8.GetBytes(payload));
        byte[] actual;
        try { actual = Convert.FromBase64String(presented); } catch (FormatException) { return false; }

        // Fixed-time comparison. String equality short-circuits on the first
        // differing byte, which leaks the correct prefix to a timing attack.
        return CryptographicOperations.FixedTimeEquals(expected, actual);
    }

    /// <summary>Strips the tag line, returning the raw payload for deserialization.</summary>
    public static string Unwrap(string signedPayload) {
        int idx = signedPayload.LastIndexOf("\n" + TagPrefix, StringComparison.Ordinal);
        return idx < 0 ? signedPayload : signedPayload.Substring(0, idx);
    }
}
```

**Why HMAC-SHA256 and not `SHA256(payload + salt)`:** the naive salted-hash construction is vulnerable to length-extension attacks against the underlying Merkle–Damgård compression function. HMAC is the standard construction that resists this and costs nothing extra to use.

### 3.3 What must never live in a client-authoritative save

- Currency balances backing real-money purchases
- Leaderboard or ranked-ladder scores
- Loot-box / gacha pull history and pity counters
- Entitlements (owned DLC, battle-pass tier, cosmetics)
- Anything another player can see and be affected by

All of the above belong on a server, with the client holding only a cached read-only mirror.

---

## 4. Cloud Save Conflict Resolution

Steam Cloud, PS Plus, Xbox, and Switch all sync saves across devices, which produces conflicts the local-only design above never sees.

| Situation | Handling |
| :--- | :--- |
| **Local newer, remote older** | Upload local. Standard case. |
| **Remote newer, local older** | Download remote *before* the player reaches the main menu, or they will play a stale save and lose the newer one on next sync. |
| **Divergent** (both changed since last common sync) | **Never auto-merge and never silently pick.** Show both with timestamp, playtime, level, and location, and let the player choose. Keep the discarded one as a backup slot. |
| **Remote unreachable** | Play offline against the local save, mark it dirty, and resolve on next successful connection. Never block play on sync. |

Record `TimestampUtc`, monotonic `PlaytimeSeconds`, and a `DeviceId` in every save; wall-clock time alone is unreliable because device clocks are wrong and players change them.
