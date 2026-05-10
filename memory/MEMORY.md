# OSS Memory Index

> **Snapshot date:** 2026-05-10T11:39:25Z
> **DB:** [`memory/index.db`](index.db) — auto-generated, regenerable via `python tools/reindex.py`
> **Schema:** [`memory/schema.sql`](schema.sql)

This file is loaded on every OSS-related question. Each line below is a one-line hook into a deeper file. Keep entries terse — full content lives in the linked file.

## Targets
- [target.md](target.md) — Distribution, SaaS, Internal-tool

## Policies
- [policies/oss-compliance.md](policies/oss-compliance.md) — baseline OSS compliance checklist
- [policies/license-compatibility.md](policies/license-compatibility.md) — SPDX license matrix
- [policies/vuln-triage.md](policies/vuln-triage.md) — severity → action mapping

## Languages (covered)
- [languages/java.md](languages/java.md) — Maven / Gradle ecosystem notes

## Packages
_Populated by ingest. Top entries (by vuln count) are listed here; full set under `memory/packages/`._

<!-- ingest:packages:start -->
- [com.fasterxml.jackson.core:jackson-databind](packages/com.fasterxml.jackson.core/jackson-databind.md) — 40 vulns, Apache-2.0
- [org.apache.logging.log4j:log4j-core](packages/org.apache.logging.log4j/log4j-core.md) — 7 vulns, Apache-2.0
- [com.fasterxml.jackson.core:jackson-core](packages/com.fasterxml.jackson.core/jackson-core.md) — 3 vulns, Apache-2.0
- [com.fasterxml.jackson.core:jackson-annotations](packages/com.fasterxml.jackson.core/jackson-annotations.md) — 0 vulns, Apache-2.0
- [org.apache.logging.log4j:log4j-api](packages/org.apache.logging.log4j/log4j-api.md) — 0 vulns, Apache-2.0
<!-- ingest:packages:end -->

## Vulnerabilities (CRITICAL / HIGH highlights)
<!-- ingest:vulns:start -->
- [GHSA-4w82-r329-3q67](vulnerabilities/GHSA-4w82-r329-3q67.md) — **CRITICAL** Deserialization of Untrusted Data in jackson-databind
- [GHSA-5p34-5m6p-p58g](vulnerabilities/GHSA-5p34-5m6p-p58g.md) — **CRITICAL** jackson-databind mishandles the interaction between serialization gadgets and...
- [GHSA-7rjr-3q55-vv33](vulnerabilities/GHSA-7rjr-3q55-vv33.md) — **CRITICAL** Incomplete fix for Apache Log4j vulnerability
- [GHSA-gww7-p5w4-wrfv](vulnerabilities/GHSA-gww7-p5w4-wrfv.md) — **CRITICAL** Deserialization of Untrusted Data in jackson-databind
- [GHSA-jfh8-c2jp-5v3q](vulnerabilities/GHSA-jfh8-c2jp-5v3q.md) — **CRITICAL** Remote code injection in Log4j
- [GHSA-p43x-xfjf-5jhr](vulnerabilities/GHSA-p43x-xfjf-5jhr.md) — **CRITICAL** jackson-databind mishandles the interaction between serialization gadgets and...
- [GHSA-q93h-jc49-78gg](vulnerabilities/GHSA-q93h-jc49-78gg.md) — **CRITICAL** jackson-databind mishandles the interaction between serialization gadgets and...
- [GHSA-27xj-rqx5-2255](vulnerabilities/GHSA-27xj-rqx5-2255.md) — **HIGH** jackson-databind mishandles the interaction between serialization gadgets and...
- [GHSA-288c-cq4h-88gq](vulnerabilities/GHSA-288c-cq4h-88gq.md) — **HIGH** XML External Entity (XXE) Injection in Jackson Databind
- [GHSA-57j2-w4cx-62h2](vulnerabilities/GHSA-57j2-w4cx-62h2.md) — **HIGH** Deeply nested json in jackson-databind
- [GHSA-58pp-9c76-5625](vulnerabilities/GHSA-58pp-9c76-5625.md) — **HIGH** jackson-databind mishandles the interaction between serialization gadgets and...
- [GHSA-5949-rw7g-wx7w](vulnerabilities/GHSA-5949-rw7g-wx7w.md) — **HIGH** Deserialization of untrusted data in jackson-databind
- [GHSA-5r5r-6hpj-8gg9](vulnerabilities/GHSA-5r5r-6hpj-8gg9.md) — **HIGH** Serialization gadget exploit in jackson-databind
- [GHSA-758m-v56v-grj4](vulnerabilities/GHSA-758m-v56v-grj4.md) — **HIGH** jackson-databind mishandles the interaction between serialization gadgets and...
- [GHSA-89qr-369f-5m5x](vulnerabilities/GHSA-89qr-369f-5m5x.md) — **HIGH** Unsafe Deserialization in jackson-databind
- [GHSA-8c4j-34r4-xr8g](vulnerabilities/GHSA-8c4j-34r4-xr8g.md) — **HIGH** Unsafe Deserialization in jackson-databind
- [GHSA-8w26-6f25-cm9x](vulnerabilities/GHSA-8w26-6f25-cm9x.md) — **HIGH** Unsafe Deserialization in jackson-databind
- [GHSA-95cm-88f5-f2c7](vulnerabilities/GHSA-95cm-88f5-f2c7.md) — **HIGH** jackson-databind mishandles the interaction between serialization gadgets and...
- [GHSA-9gph-22xh-8x98](vulnerabilities/GHSA-9gph-22xh-8x98.md) — **HIGH** Unsafe Deserialization in jackson-databind
- [GHSA-9m6f-7xcq-8vf8](vulnerabilities/GHSA-9m6f-7xcq-8vf8.md) — **HIGH** Unsafe Deserialization in jackson-databind
- [GHSA-9vvp-fxw6-jcxr](vulnerabilities/GHSA-9vvp-fxw6-jcxr.md) — **HIGH** jackson-databind mishandles the interaction between serialization gadgets and...
- [GHSA-c265-37vj-cwcc](vulnerabilities/GHSA-c265-37vj-cwcc.md) — **HIGH** Deserialization of untrusted data in Jackson Databind
- [GHSA-c2q3-4qrh-fm48](vulnerabilities/GHSA-c2q3-4qrh-fm48.md) — **HIGH** Deserialization of untrusted data in Jackson Databind
- [GHSA-cvm9-fjm9-3572](vulnerabilities/GHSA-cvm9-fjm9-3572.md) — **HIGH** Unsafe Deserialization in jackson-databind
- [GHSA-f9xh-2qgp-cq57](vulnerabilities/GHSA-f9xh-2qgp-cq57.md) — **HIGH** Unsafe Deserialization in jackson-databind
<!-- ingest:vulns:end -->

## Licenses
<!-- ingest:licenses:start -->
- [Apache-2.0](licenses/Apache-2.0.md) — permissive
<!-- ingest:licenses:end -->

## Reports indexed
<!-- ingest:sources:start -->
- `ort-report-9df2565e` (ort-report-md) — input/ort-report-9df2565e.md — 2026-05-08T15:50:31Z
<!-- ingest:sources:end -->

## Learnings
_Manually curated cross-report patterns. Preserved across reindex._

<!-- learnings (manual) -->
