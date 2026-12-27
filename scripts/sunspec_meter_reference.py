"""Pure synthetic reference after structural discovery; no Modbus IO, no control."""
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
import re

class Status(str, Enum):
    QUALIFIED_SYNTHETIC = "qualified_synthetic"
    UNVERIFIED = "unverified"
    UNSUPPORTED = "unsupported"
    EXPIRED = "expired"
    MISSING = "missing"
    INVALID = "invalid"
    REPLAY = "replay"

class Role(str, Enum):
    GRID = "grid"
    INVERTER = "inverter_ac"
    BATTERY_SOC = "battery_soc"

# SunSpec Alliance model release v2026-04-20, exact JSON blobs.
# Model lengths are sum of point sizes minus ID and L (no groups).
# No physical address is specified; named values come from same decoded window.
SCHEMAS = {
    203: ("d3b9cb2c453884bbb5c2ec0c34989c27fdeb0881",105, "W","W_SF","int16","W",Role.GRID),
    701: ("3aaf07b0aff204c3c348d98603ba65a4461b8339",153,"W","W_SF","int16","W",Role.INVERTER),
    713: ("6bda241644a0ee076a5258a64149d2c312e1edf5",7,"SoC","Pct_SF","uint16","Pct",Role.BATTERY_SOC),
}
ID = re.compile(r"synthetic-[A-Za-z0-9_-]{1,80}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")

@dataclass(frozen=True)
class Binding:
    source: str
    device: str
    firmware: str
    schema_blob: str
    model: int
    occurrence: int
    payload_words: int
    topology_evidence: str
    commissioning_evidence: str

@dataclass(frozen=True)
class Profile:
    binding: Binding
    role: Role
    expires_at: int
    max_age: int
    # grid only: +1 raw positive means import; -1 raw negative means import.
    # Must be established by independent commissioning evidence, not model 203.
    grid_import_sign: int | None = None
    battery_present: bool = False

@dataclass(frozen=True)
class Observation:
    binding: Binding
    scanned_ok: bool
    target_present: bool
    field: str
    scale_field: str
    unit: str
    value_word: int | None
    scale_word: int | None
    sample_sequence: int
    sample_time: int
    # Same acquisition identity for value and scale; supplied by upstream.
    value_capture: str
    scale_capture: str

@dataclass(frozen=True)
class Result:
    status: Status
    role: Role | None = None
    value: Decimal | None = None
    unit: str | None = None
    grid_import_w: Decimal | None = None
    grid_export_w: Decimal | None = None
    sequence: int | None = None

def denied(status):
    return Result(status)

def integer(v):
    return type(v) is int

def nonnegative_int(v):
    return integer(v) and v >= 0

def word(v):
    return integer(v) and 0 <= v <= 65535

def signed(v):
    return v if v < 32768 else v-65536

def trusted_binding(b):
    return (isinstance(b,Binding) and
        all(isinstance(v,str) and ID.fullmatch(v) for v in (b.source,b.device,b.firmware)) and
        all(isinstance(v,str) and SHA256.fullmatch(v) and v!="0"*64 for v in (b.topology_evidence,b.commissioning_evidence)) and
        nonnegative_int(b.model) and nonnegative_int(b.payload_words) and nonnegative_int(b.occurrence)
        and b.occurrence <= 23)

def admit(profile: Profile | None, sample: Observation, now: int,
          last_accepted_sequence: int | None = None) -> Result:
    """No externally authenticated identity. Only synthetic identifiers admitted.
    Caller-owned replay cursor must be committed separately before real consumption.
    No production-qualified status exists.
    """
    if not isinstance(profile,Profile) or not trusted_binding(profile.binding):
        return denied(Status.UNVERIFIED)
    if not isinstance(sample,Observation) or not trusted_binding(sample.binding):
        return denied(Status.UNVERIFIED)
    if sample.binding != profile.binding:
        return denied(Status.UNVERIFIED)
    p=profile.binding
    if type(profile.role) is not Role:
        return denied(Status.UNVERIFIED)
    if not all(nonnegative_int(x) for x in (now,profile.expires_at,profile.max_age,sample.sample_time,sample.sample_sequence)):
        return denied(Status.INVALID)
    if profile.max_age==0 or sample.sample_time>now:
        return denied(Status.INVALID)
    if now>=profile.expires_at or now-sample.sample_time>profile.max_age:
        return denied(Status.EXPIRED)
    if last_accepted_sequence is not None:
        if not nonnegative_int(last_accepted_sequence): return denied(Status.INVALID)
        if sample.sample_sequence<=last_accepted_sequence: return denied(Status.REPLAY)
    if sample.scanned_ok is not True:
        return denied(Status.INVALID)
    if sample.target_present is not True:
        return denied(Status.MISSING if sample.target_present is False else Status.INVALID)
    schema=SCHEMAS.get(p.model)
    if schema is None:
        return denied(Status.UNSUPPORTED)
    sha,length,field,sf,typ,unit,role=schema
    if p.schema_blob!=sha or p.payload_words!=length:
        return denied(Status.UNVERIFIED)
    if profile.role != role:
        return denied(Status.UNSUPPORTED)
    if profile.role is Role.GRID:
        if not integer(profile.grid_import_sign) or profile.grid_import_sign not in (-1,1):
            return denied(Status.UNVERIFIED)
    elif profile.grid_import_sign is not None:
        return denied(Status.INVALID)
    if role is Role.BATTERY_SOC and profile.battery_present is not True:
        return denied(Status.UNVERIFIED)
    if (sample.field,sample.scale_field,sample.unit)!=(field,sf,unit):
        return denied(Status.UNSUPPORTED)
    if not (isinstance(sample.value_capture,str) and ID.fullmatch(sample.value_capture)
            and sample.value_capture==sample.scale_capture):
        return denied(Status.UNVERIFIED)
    if sample.value_word is None or sample.scale_word is None:
        return denied(Status.MISSING)
    if not word(sample.value_word) or not word(sample.scale_word):
        return denied(Status.INVALID)
    if sample.scale_word==0x8000 or sample.value_word==(0x8000 if typ=="int16" else 0xffff):
        return denied(Status.MISSING)
    exponent=signed(sample.scale_word)
    # Official SunSpec sunssf range, NOT device-specific physical limit.
    if not -10 <= exponent <= 10:
        return denied(Status.INVALID)
    mantissa=signed(sample.value_word) if typ=="int16" else sample.value_word
    value=Decimal(mantissa).scaleb(exponent)
    imp=exp=None
    if role is Role.GRID:
        value*=profile.grid_import_sign
        imp=max(value,Decimal(0))
        exp=max(-value,Decimal(0))
    if role is Role.BATTERY_SOC and not Decimal(0)<=value<=Decimal(100):
        return denied(Status.INVALID)
    return Result(Status.QUALIFIED_SYNTHETIC,role,value,unit,imp,exp,sample.sample_sequence)
