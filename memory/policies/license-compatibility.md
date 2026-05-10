---
type: policy
id: license-compatibility
tags: [policy, license, spdx, compatibility]
updated: 2026-05-08
---

# License Compatibility Matrix

Quick reference for SPDX licenses commonly seen in OSS scans. Definitive judgment requires legal review — this is a working approximation.

## Categories

| Category | Examples | What it means |
|---|---|---|
| **Permissive** | Apache-2.0, MIT, BSD-2-Clause, BSD-3-Clause, ISC, Zlib | Use freely, including in proprietary products. Usually attribution required. |
| **Weak copyleft** | LGPL-2.1, LGPL-3.0, MPL-2.0, EPL-2.0, CDDL-1.0 | Modifications to the licensed component must be shared; the larger work that links to it can stay proprietary, with conditions. |
| **Strong copyleft** | GPL-2.0, GPL-3.0 | Derivative works (including statically linked binaries) must be GPL. Generally incompatible with closed-source distribution. |
| **Network copyleft** | AGPL-3.0 | GPL + the "network use" clause: serving the software over a network counts as distribution → source must be offered to users. |
| **Source-available (non-OSI)** | SSPL, BUSL-1.1, Commons-Clause | Not OSI-approved. Often restrict commercial use, hosting, or competing services. Treat as proprietary unless legal cleared. |
| **Public domain / equivalents** | CC0-1.0, Unlicense, 0BSD | No restrictions. |
| **Unknown / NOASSERTION** | — | Investigate before shipping. Could be anything. |

## Compatibility quick-reference (combining vs. our project)

| Their license → | Apache-2.0 | MIT | LGPL-2.1 | MPL-2.0 | GPL-3.0 | AGPL-3.0 | SSPL |
|---|---|---|---|---|---|---|---|
| **Distribution (binary)** | OK | OK | conditional (dynamic) | conditional (file boundary) | block | block | block |
| **SaaS (no binary)** | OK | OK | OK | OK | OK | conditional (legal) | conditional (legal) |
| **Library we publish** | OK | OK | conditional | conditional | viral if linked | viral on use | block |

## Notes

- **Apache-2.0 vs GPL-2.0:** Apache-2.0 patent terms are incompatible with GPL-2.0; combining triggers GPL-3.0 fix or relicense.
- **MPL-2.0 file boundary:** the "weak copyleft" applies per file, so adjacent proprietary code in the same project is fine if files stay separate.
- **LGPL dynamic linking:** must allow end-users to swap in a modified LGPL'd library. Static linking generally requires the surrounding work be LGPL-compatible.
- **AGPL on SaaS:** if any AGPL code is part of the user-facing service, the entire service may be subject to AGPL — talk to legal before adopting.

## When you see "NOASSERTION", "NONE", or a non-SPDX string

Do not auto-treat as permissive. Open the package's source repo, find the actual `LICENSE` / `COPYING` file, and curate the SPDX id manually (drop a note into the package's MD file).
