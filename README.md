# evcc-blood

**Start here:** [Research status, reproducibility and supported/unsupported scope](RESEARCH_STATUS.md). This distinguishes the default branch from unmerged native experiments, exact test evidence and live-device acceptance criteria.

Experimental independent Blood implementation of energy planning. The paired public reference is [evcc-rattle](https://github.com/LordGnomish/evcc-rattle). No real household configuration, credentials, device transport, production control, deployment or application-level readiness is included.

## Native CI

GitHub-hosted Ubuntu 26.04 only. Blood v0.0.23 archive pinned by official release SHA-256; Clang identity, check, lint, native test counts and binary hashes retained as CI evidence. Compiler smoke and application-native gates are deliberately separate. Missing reviewed native application source/tests is HOLD, never a successful product test.

## Review acceptance

Shared immutable fixture IDs and exact expected outputs, independent reference comparison, deterministic failure/negative/mutation tests, complete native discovery and execution, no skips/refusals, scoped proofs, repeatable compile/runtime/RSS/artifact size measurements on identical inputs. Dependency inventory/SBOM, vulnerability/license checks and upgrade/rollback workflow remain separate required follow-ups. No production operation or runner access from this project; do not use unaudited Blood TLS/crypto. Current development status: native research candidate; application parity and production acceptance are not established. Evidence for earlier revisions is recorded separately in RESEARCH_STATUS.md; acceptance of an integrated candidate requires fresh exact-head CI.
