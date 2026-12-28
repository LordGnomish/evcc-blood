# Forecast uncertainty budget (research only)

A pure native advisory over an independently admitted complete forecast horizon: each demand/PV bound is already normalized battery-side usable Wh. Input provenance flags are fixture assertions, never actual source authentication. Original capture and bounded TTL use a half-open interval; absent forecasts are rejected, not imputed as zero.

Lower budget adds protected reserve to nonnegative aggregate pessimistic energy deficit, capped at usable capacity. Upper headroom budget leaves space for nonnegative optimistic surplus without consuming protected reserve. If lower exceeds upper, reserve has priority; if aggregate pessimistic deficit exceeds usable energy above reserve, report residual shortfall. No command, price recommendation or reserve change is emitted. SOC below reserve is valid observation, not authorization.

**Aggregate totals cannot prove chronological feasibility, charge/discharge rates, grid/island behavior, per-phase envelope, thermal/vehicle constraints, efficiencies or actual solar production.** A chronological optimizer still has to recheck slot constraints, forecast receipt identity, current physical state and independent safety. Conflict and shortfall imply no automatic action. Identical 34 named synthetic cases are implemented in Rattle separately. Native CI evidence is reported after execution.
