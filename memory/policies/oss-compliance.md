---
type: policy
id: oss-compliance
tags: [policy, baseline, compliance]
updated: 2026-05-08
---

# OSS Compliance — Baseline

The minimum bar a release should meet, regardless of target. Target-specific overrides live in [`target.md`](../target.md).

## Pre-release checklist

1. **SBOM generated and archived.** CycloneDX or SPDX format, attached to the release artifact.
2. **No CRITICAL vulns** in directly-imported deps. CRITICAL vulns in transitive deps require either an upgrade, an exclusion + override, or a documented exception.
3. **License inventory matches policy.** Every dep's `declared_license` is in the active target's `allowed` or `conditional` list. Anything in `forbidden` blocks the release.
4. **Conditional licenses have their conditions met.** LGPL → dynamic linking documented. MPL-2.0 → file boundaries preserved. EPL-2.0 → legal sign-off.
5. **Attribution.** If target requires attribution, `NOTICE.md` (or equivalent) lists every dep with name, version, license, and copyright line.
6. **Copyleft propagation check.** No GPL/AGPL deps if the target is binary distribution and the linkage is static — unless the host project itself is GPL-compatible.

## Reachability discount (SaaS only)

For SaaS targets, an unreachable HIGH/CRITICAL vuln may be downgraded to "track" status if:
- The vulnerable code path is statically determined unreachable, **and**
- A note is filed in [`memory/learnings/`](../learnings/) explaining the analysis.

Do NOT apply this discount to Distribution (the binary may be used in unforeseen ways).

## When in doubt

- Prefer upgrading to a non-vulnerable version over excluding.
- Prefer permissive (Apache-2.0, MIT, BSD) when picking new deps.
- Document every exception. An undocumented exception becomes a future surprise.
