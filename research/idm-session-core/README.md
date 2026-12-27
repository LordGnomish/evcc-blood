# IDM synthetic correlated read session

This pure Blood laboratory package has no network capability and no runtime credentials or address configuration. It calls the existing `idm_core.idm_read_gate`, `modbus_frame.parse_read_frame` and `idm_core.idm_power_words` instead of reimplementing their policy, frame and conservative power bounds.

A synthetic owning caller creates a new nonzero session epoch; start consumes the idle state and returns one FC04 two-register request. Feed consumes the outstanding state, checks the same epoch and independently attested profile/device/firmware, rejects stale/backwards time, bounds the entire exchange to the half-open interval [start,start+200 ms), and accumulates at most 13 bytes. Zero-byte timer ticks never renew the budget. The model requires explicit synthetic message-end evidence before it accepts an exact frame; wrong MBAP fields, transaction, unit, function, byte count, exception, truncation or extra bytes consume the session without a sample. The final normalized interval is an electrical power candidate; valid zero is distinct from denial. The reported capture lower bound is the request start, not a proof of device-internal sampling time. Results always have trusted=false.

The constants in the tests (including PDU offset 123, unit 255 and word-order alternatives) are imaginary profile fixtures only. The manufacturer label 4122 is not a wire address. No installed firmware, device identity, actual offset, encoding or word order is claimed. No socket, scan, write, actuator, thermal policy, or production command. A real transport must implement the serial epoch allocator, monotonic clock and exact framing/connection ownership; this model cannot establish those external facts or persistent anti-replay. Keep NAVIGATOR native safety independent.

Run in an isolated compatible Blood 0.0.23 workspace:
```sh
blood pkg lock
blood test research/idm-session-core/main.blood --list
blood check research/idm-session-core/main.blood
blood lint research/idm-session-core/main.blood
blood test research/idm-session-core/main.blood --engine native
```
The dedicated CI gate separately verifies exact discovery names (40) and native execution counts (40 passed, no failed/skipped/refused); it does not replace existing core/application suites.
