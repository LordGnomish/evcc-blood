# Synthetic fixture cases

The fixture manifest is independently reviewed against the current bounded native source. Each case is expanded into a native test in `main.blood`. These are exact narrow projection/admission cases, not full Python, Rattle, or hardware parity; no transport or production use. Native CI must pass all declared tests with zero failures, skips, or refusals.
