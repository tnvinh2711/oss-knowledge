---
type: target
updated: 2026-05-08
---

# Project Targets

Edit this file to define how OSS dependencies should be governed for each delivery form of your project. Each target gets its own `## Target: <Name>` block. The `oss-memory` skill loads this file and uses the active target's policy when answering compliance questions.

> **How to indicate the active target.** When asking a compliance question, mention the target by name (e.g. *"For the Distribution target, ..."*). If you don't, the agent assumes the first target listed below.

---

## Target: Distribution

### Form
- distribution_form: binary
- end_user_visible: true
- redistribution: true

### License Policy
- **allowed**: Apache-2.0, MIT, BSD-2-Clause, BSD-3-Clause, ISC, Zlib, Unlicense, 0BSD
- **conditional**:
  - LGPL-2.1, LGPL-3.0 — only via dynamic linking, no modification
  - MPL-2.0 — keep MPL-licensed files separate, retain headers
  - EPL-2.0 — consult legal
- **forbidden**: GPL-2.0, GPL-3.0, AGPL-3.0, SSPL, Commons-Clause, BUSL-1.1
- attribution_required: true (NOTICE.md with name, license, copyright per dependency)

### Vulnerability Policy
- block_release: severity ∈ {CRITICAL}
- require_mitigation_before_release: severity ∈ {HIGH}
- track_only: severity ∈ {MEDIUM, LOW}
- max_age_unfixed_high_days: 30

### Compliance
- sbom_required: true (CycloneDX or SPDX)
- review_cadence: per-release
- copyleft_scan: every build

---

## Target: SaaS

### Form
- distribution_form: service
- end_user_visible: false
- redistribution: false

### License Policy
- **allowed**: Apache-2.0, MIT, BSD-2-Clause, BSD-3-Clause, ISC, Zlib, MPL-2.0, LGPL-2.1, LGPL-3.0, GPL-2.0, GPL-3.0
- **conditional**:
  - AGPL-3.0 — network-use clause; legal review
  - SSPL — block if competing as a managed service
- **forbidden**: proprietary EULAs that restrict SaaS usage
- attribution_required: optional (about / credits page)

### Vulnerability Policy
- block_release: severity ∈ {CRITICAL} **and** vuln is reachable in runtime path
- require_mitigation_before_release: severity ∈ {HIGH} reachable
- patch_sla_critical_hours: 48
- track_only: severity ∈ {MEDIUM, LOW}

### Compliance
- sbom_required: true (internal audit)
- continuous_scan: enabled
- review_cadence: monthly

---

## Target: Internal-tool

> Placeholder — adapt to your internal tooling needs (e.g. CI scripts, employee-only dashboards).

### Form
- distribution_form: internal
- end_user_visible: false
- redistribution: false

### License Policy
- **allowed**: any OSI-approved license
- **forbidden**: licenses with field-of-use restrictions that conflict with internal use
- attribution_required: false

### Vulnerability Policy
- block_release: none (internal-only tolerance is higher)
- track_only: severity ∈ {CRITICAL, HIGH, MEDIUM, LOW}

### Compliance
- sbom_required: false
- review_cadence: ad-hoc
