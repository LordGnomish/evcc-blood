# Research status and reproducibility

Snapshot reviewed 2026-12-27. Default branch and draft are deliberately distinguished. This is a research companion to [evcc-rattle](https://github.com/LordGnomish/evcc-rattle), not a released controller.

## Default branch

Main has a minimal README; the application and native CI scaffold are not present there. Do not attempt installation, native commands or device integration from main. The active application research is in [draft PR #1](https://github.com/LordGnomish/evcc-blood/pull/1), reviewed head [98abb64](https://github.com/LordGnomish/evcc-blood/tree/98abb646e2ae22adef109affe672c23bcdc69127). Its README and native-slice document describe earlier scaffold/13-test scope, not the current research implementation: it now contains local synthetic native executables and strictly bounded transport candidates, but no proven real devices or production readiness.

## Unmerged native Blood experiment

The pinned [workflow](https://github.com/LordGnomish/evcc-blood/blob/98abb646e2ae22adef109affe672c23bcdc69127/.github/workflows/research-blood-native.yml) uses Ubuntu 26.04 hosted runner, official Blood v0.0.23 x86-64 archive with SHA-256 verification, Clang >=16 and isolated cache. Follow its setup and build commands in a disposable research environment; do not use a production host or self-hosted public runner. Once the verified binary is on PATH:

```sh
blood pkg lock
blood check
blood lint
blood test main.blood --engine native
blood build experiment.main --release -o /tmp/blood-energy-research
python3 scripts/check_shadow_cli.py /tmp/blood-energy-research
python3 scripts/check_tariff_shadow_cli.py /tmp/blood-energy-research tariff
python3 scripts/check_goe_shadow_cli.py /tmp/blood-energy-research goe
python3 scripts/check_idm_cli.py /tmp/blood-energy-research idm
python3 scripts/check_hems_mcp.py /tmp/blood-energy-research blood
```

The reviewed source declares 1,020 expected main native tests. Workflow asserts picked=executed=passed=expected and zero failed/skipped/refused, separately checks 132 IDM, 303 SMA, 38 Modbus frame, 87 go-e HTTP core tests, and builds/checks additional loopback and CLI suites. These are declared CI criteria, not independently recounted test logs. Compiler-smoke is a separate single-test lane; a pass there is not application acceptance. [Native hosted workflow](https://github.com/LordGnomish/evcc-blood/actions/runs/52128657073) and [direct transport loopback workflow](https://github.com/LordGnomish/evcc-blood/actions/runs/52128657047) both returned success at the reviewed exact head. No command was rerun for this docs change. Strengthen discovery checking separately: the current parser captures listed but does not assert listed equals expected. Missing native execution, skipped/refused cases, incomplete discovery or unsupported devices should block release.

## Scope and acceptance boundary

This project is research, not a supported evcc replacement. No releases, production service, commissioning, or live control are established by the evidence below. A green native test is not a hardware test; conditional foreign assertions are not universal proofs. Never connect these examples to a real device or publish real endpoints, credentials, VINs, time series or home configurations.

| Candidate area | What exists in research | What is not established |
|---|---|---|
| Energy planning | Synthetic tariff horizon, battery reserve/target, shared EV and battery budget, physical slot checks, forecast/chronology, AC balance and historical cost | Authenticated fresh forecast/tariff/meter inputs, actual topology, physical commissioning and complete control loop |
| go-e | Strict bounded status decoder, Modbus framing research, fixed HTTP loopback and separate constrained direct-read transport candidate | Actual charger identity/firmware, measured current and power, real transport admission, any write or scheduling command |
| Tesla | Identity-bound normalized usable SoC and charge-limit/freshness policies, synthetic vehicle-to-charger pairing | Authorized Fleet integration, actual pairing, measured power; no wake, vehicle commands or V2H |
| Other EV/PHEV | Charger-level proposal logic can be tested independently of a vehicle maker | Vehicle-specific SoC, usable capacity, charge limit or departure readiness must come from an independently verified source; never infer identity from plug state |
| SMA | Typed word/sentinel decoding, profile admission, Modbus loopback and synthetic reserve accounting | Exact installed device/register map, meter coverage, firmware, write semantics; device BMS, grid and islanding protections remain authoritative |
| IDM | Conditional electrical input-power decoding, profile admission and optional heat-intent logic | Installed NAVIGATOR version, exact address/encoding/word order/measurement scope; no heat-pump command. Native frost/hygiene/defrost/compressor protections remain authoritative |

The iDM manufacturer's [NAVIGATOR 2.0 technical document 812184 Rev.13](https://www.idm-energie.at/wp-content/uploads/2021/04/tu_de_812184_myiDMenergy_PV_Variable-Stromtarife_Navigator-2.0-2.pdf#page=15) documents read-only heat-pump consumption in kW, register label 4122. The [GLT extract](https://www.idm-energie.at/wp-content/uploads/2021/04/iDM-Schnittstelle-GLT.pdf) identifies it as an input register. This does not resolve installed profile, PDU offset, unit identifier, register width/encoding/word order. Obtain the exact vendor document and installed version before a separately approved read-only pilot. Unsupported, stale or missing data are unknown, not zero. No address scans, blind endian experiments, firmware changes or writes.

For a new device contribution: provide an official versioned protocol reference and licence/redistribution constraints; synthetic or redacted fixtures with independent expected output; bounds, malformed, missing, stale and identity-negative cases; a read-only adapter and explicit provenance. Do not equate reported limits with measured power. Keep private deployment configuration outside this repository. Require repeatable native and reference tests, evidence keyed to exact commits, and a separate owner-approved read-only commissioning gate. Production promotion would additionally require authenticated inputs, one writer, rollback, safety review and measured physical verification. Missing evidence is HOLD.
