---
type: language
id: java
tags: [language, java, jvm, maven, gradle]
updated: 2026-05-08
---

# Java / JVM

Notes specific to the Java ecosystem when reasoning about OSS dependencies.

## Identifiers

- **Maven coordinates:** `groupId:artifactId:version`. The `package_id` in our memory uses `groupId:artifactId` (e.g., `com.fasterxml.jackson.core:jackson-databind`).
- **Gradle:** uses the same Maven coordinates under the hood.
- The `namespace` in our schema is the `groupId`; `name` is the `artifactId`.

## Build systems seen in scans

- **Maven** — `pom.xml`. Transitive deps via `<dependency>`. Override via `<dependencyManagement>`.
- **Gradle** — `build.gradle` (Groovy) or `build.gradle.kts` (Kotlin). Override via `resolutionStrategy.force` or `constraints { }`.

## Common upgrade gotchas

- **jackson-databind 2.9 → 2.10+:** broke a few rare APIs but closed dozens of deserialization GHSAs. Worth it.
- **log4j 2.x → 2.17.1+:** required after Log4Shell (CVE-2021-44228 / GHSA-jfh8-c2jp-5v3q). Some 2.16 fix was incomplete.
- **Spring Framework 5 → 6:** Java 17 minimum, Jakarta EE namespace migration (`javax.*` → `jakarta.*`). Plan as a separate effort, not a patch upgrade.
- **Guava deprecations:** Guava classes used to leak into public APIs. Removing Guava from a public-API surface is a major version bump.

## Where vulns concentrate

- **Deserialization libs** (jackson-databind, fastjson, XStream, kryo) — the long tail of GHSAs is here. Default configurations often allow polymorphic types → gadget chains.
- **Logging frameworks** (log4j, logback) — Log4Shell-class issues from string interpolation that triggers JNDI lookups.
- **XML parsers** (xerces, dom4j) — XXE if entity resolution isn't disabled.
- **Crypto / TLS** (Bouncy Castle, jose4j) — slow-moving but high-impact when found.

## License patterns

- Apache-2.0 dominates the JVM ecosystem (Apache Foundation projects, most major libraries).
- LGPL appears in some libraries (Hibernate has LGPL history; check current version).
- Eclipse Foundation projects use EPL-2.0.
- Genuine GPL is rare in pure libraries (more common in tools/servers like JasperReports).

## Tools that produce data we ingest

- **ORT (OSS Review Toolkit):** primary source; produces `analyzer-result.yml`, `scan-result.yml`, `advisor-result.yml`, `evaluation-result.yml`, plus the markdown report.
- **OWASP Dependency-Check:** XML/JSON output; mention if you start ingesting it.
- **Trivy / Grype:** scanners; SBOM-friendly. Consider adding a parser if your team uses them.
