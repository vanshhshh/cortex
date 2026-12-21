# Security policy

The 0.2.0 research preview is the current review target. There is no support SLA or commitment to maintain earlier versions.

### Report a vulnerability

Do not publish exploit details, credentials, private paths or workspace records in Issues. If the repository Security tab offers **Report a vulnerability**, use [GitHub private reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability). Otherwise open a minimal issue asking the maintainer for a private channel without technical details. No private contact address or guaranteed response time is advertised.

### Operate within the trust boundary

* Use private, user-owned local workspaces. SQLite history and configuration backups are plaintext. Keep `.cortex` out of commits and uploads.
* Review project registration and interpreter paths before confirming. Each connected client can access retained project notes, including historical records. Its provider may receive results.
* Protocol writes require an exact, temporary grant. Labels are caller-provided. An agent with owner-level shell access can act as the owner.
* Ignore rules and filename filters are partial defenses. Never index secrets deliberately. The manual CLI and automatic runtime apply different scan rules.
* Source parsing is static. Treat identifiers and notes as untrusted data. This is not a sandbox for malicious filesystems or an authenticated multi-user service.

See [scanner limits and exclusions](UNIVERSAL_SECURITY_MODEL.md) and [concurrency assumptions](CROSS_AGENT_CONCURRENCY.md).
