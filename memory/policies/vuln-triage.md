---
type: policy
id: vuln-triage
tags: [policy, vulnerability, triage, severity]
updated: 2026-05-08
---

# Vulnerability Triage — Severity to Action

How to react when a scanner flags a vuln on one of your dependencies. Target-specific overrides live in [`target.md`](../target.md).

## Default actions by severity

| Severity | Default action | SLA (Distribution) | SLA (SaaS) |
|---|---|---|---|
| **CRITICAL** | Block release; fix or document an exception with executive sign-off | immediate | 48 hours |
| **HIGH** | Mitigate before release (upgrade, exclude, or compensating control) | ≤30 days | ≤7 days reachable / 30 days unreachable |
| **MEDIUM** | Track; schedule into the next release window | ≤90 days | ≤60 days |
| **LOW** | Track; bundle with routine upgrades | next routine | next routine |

## Triage steps when a new finding appears

1. **Verify reachability.** Is the vulnerable function/path actually called by your code? If unreachable, downgrade per the policy in [`oss-compliance.md`](oss-compliance.md) (SaaS only).
2. **Check fix availability.**
   - Direct dep → upgrade is usually a one-line change. Just do it.
   - Transitive dep → use the dependency manager's override / exclusion mechanism (Maven `dependencyManagement`, npm `overrides`, pip with constraints, etc.). Document why.
3. **No fix yet?** Options in order of preference:
   1. Apply a vendor-supplied workaround (config flag, JVM arg).
   2. Pin to a known-good prior version that lacks the vulnerable feature.
   3. Add a runtime mitigation (filter, WAF rule).
   4. Document an accepted-risk exception with sign-off + an expiration date.
4. **Re-scan after fix.** Make sure the upgrade didn't introduce a new vuln.

## Common patterns

- **Many GHSAs on one package, all the same root cause** → group them. One fix often closes all (e.g. jackson-databind 2.9 → 2.10 closed dozens of "unsafe deserialization" GHSAs at once). Save the pattern as a [`learnings/`](../learnings/) entry.
- **Old major version with no patch** → migrate. The longer you defer, the bigger the upgrade pain.
- **Same vuln across many projects** → this is an org-level signal. File a tracking issue and coordinate the fix.

## When the scanner is wrong

- **False positive:** the scanner matched a version range but your code uses a back-patched build. Verify with the upstream advisory, then add a curation in your scanner's config (don't silence in memory — silence at the source).
- **Severity mismatch:** scanners disagree (NVD vs GitHub Advisory vs vendor). Take the higher severity by default; downgrade only with explicit reasoning.
