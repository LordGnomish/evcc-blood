"""Independent, hand-specified expected vectors for Python and native Blood."""
import json
from pathlib import Path
from sunspec_meter_reference import *
from dataclasses import replace
from decimal import Decimal
V=[]
S={Status.UNVERIFIED:0,Status.UNSUPPORTED:1,Status.EXPIRED:2,Status.MISSING:3,Status.INVALID:4,Status.REPLAY:5,Status.QUALIFIED_SYNTHETIC:6}
R={Role.GRID:1,Role.INVERTER:2,Role.BATTERY_SOC:3}
def v(name,model=203,raw=1234,sf=0,expected=(6,1,False,1234,10,1234,0,5),mut_b={},mut_o={},mut_p={},mut_s={},now=100,cursor=None):
    sha,size,field,scale,_,unit,role=SCHEMAS[model]
    b=[1,2,3,*[int(sha[i:i+8],16) for i in range(0,40,8)],model,0,size,4,5]
    p=[R[role],1000,10,1 if model==203 else 0,int(model==713)]
    f=2 if model==713 else 1
    s=[1,1,f,f,f,raw,sf,5,100,6,6]
    for k,val in mut_b.items():b[k]=val
    o=b.copy()
    for target,mut in [(o,mut_o),(p,mut_p),(s,mut_s)]:
        for k,val in mut.items():target[k]=val
    V.append(dict(name=name,b=b,o=o,p=p,s=s,now=now,cursor=cursor,expected=list(expected)))
def fail(n,status,**kw):v(n,expected=(status,0,False,0,0,0,0,0),**kw)
v("grid_positive_import")
v("grid_negative_export",raw=65536-321,sf=65535,expected=(6,1,True,321,9,0,321,5))
v("grid_reverse_orientation",mut_p={3:2},expected=(6,1,True,1234,10,0,1234,5))
v("grid_zero",raw=0,expected=(6,1,False,0,10,0,0,5))
fail("grid_direction_unset",0,mut_p={3:0})
v("inverter_absorption",model=701,raw=65536-321,expected=(6,2,True,321,10,0,0,5))
fail("model701_grid_relabel",1,model=701,mut_p={0:1,3:1})
fail("model203_inverter_relabel",1,mut_p={0:2,3:0})
v("battery_soc",model=713,raw=755,sf=65535,expected=(6,3,False,755,9,0,0,5))
fail("battery_presence",0,model=713,raw=0,mut_p={4:0})
fail("battery_percent_limit",4,model=713,raw=101)
fail("signed_missing_sentinel",3,raw=32768)
fail("unsigned_missing_sentinel",3,model=713,raw=65535)
fail("scale_missing_sentinel",3,sf=32768)
fail("scale_limit",4,sf=11)
v("exact_no_power_bound",raw=32767,sf=10,expected=(6,1,False,32767,20,32767,0,5))
fail("binding_firmware_mismatch",0,mut_o={2:99})
fail("schema_length_mismatch",0,mut_b={10:104})
fail("commissioning_missing",0,mut_b={12:0})
fail("unknown_model",1,mut_b={8:213})
fail("scan_invalid",4,mut_s={0:0})
fail("target_absent",3,mut_s={1:0})
fail("field_wrong",1,mut_s={2:2})
fail("unit_wrong",1,mut_s={4:2})
fail("capture_mismatch",0,mut_s={10:99})
fail("stale",2,now=111)
fail("profile_expired",2,mut_p={1:100})
fail("future",4,mut_s={8:101})
fail("replay",5,cursor=5)
fail("word_missing",3,raw=65536)
fail("word_invalid",4,raw=65537)
def binding(b):
    def ident(n):return "synthetic-"+str(n) if n else ""
    return Binding(ident(b[0]),ident(b[1]),ident(b[2]),"".join(f"{n:08x}" for n in b[3:8]),b[8],b[9],b[10],f"{b[11]:064x}",f"{b[12]:064x}")
def to_reference(x):
    pp=x["p"];s=x["s"];role={1:Role.GRID,2:Role.INVERTER,3:Role.BATTERY_SOC}[pp[0]]
    p=Profile(binding(x["b"]),role,pp[1],pp[2],{0:None,1:1,2:-1}[pp[3]],bool(pp[4]))
    obs=Observation(binding(x["o"]),bool(s[0]),bool(s[1]),{1:"W",2:"SoC"}[s[2]],{1:"W_SF",2:"Pct_SF"}[s[3]],{1:"W",2:"Pct"}[s[4]],None if s[5]==65536 else s[5],None if s[6]==65536 else s[6],s[7],s[8],"synthetic-"+str(s[9]),"synthetic-"+str(s[10]))
    return admit(p,obs,x["now"],x["cursor"])
def validate():
    for x in V:
        st,role,neg,mag,bias,imp,exp,seq=x["expected"]
        r=to_reference(x)
        assert S[r.status]==st,(x,r)
        if st==6:
            d=Decimal(mag).scaleb(bias-10)
            assert R[r.role]==role and r.value==(-d if neg else d) and r.sequence==seq,(x,r)
            assert r.grid_import_w==(Decimal(imp).scaleb(bias-10) if role==1 else None)
            assert r.grid_export_w==(Decimal(exp).scaleb(bias-10) if role==1 else None)
        else: assert r==Result(r.status)
    print(f"{len(V)}/{len(V)} independently specified shared vectors passed Python reference")
def render():
    def arr(xs):return "["+",".join(str(x)+"u64" for x in xs)+"]"
    out=[]
    for x in V:
        a=x["expected"]
        c=x["cursor"]
        expr=f'admit({arr(x["b"])},{arr(x["o"])},{arr(x["p"])},{arr(x["s"])},{x["now"]}u64,{str(c is not None).lower()},{c or 0}u64)'
        out.append(f'test "meter_{x["name"]}" {{\n    let r={expr}\n')
        for field,val in zip(("status","role","negative","magnitude","exponent_bias","grid_import","grid_export","sequence"),a):
            val=str(val).lower() if type(val)==bool else str(val)+("u32" if field=="status" else "u64")
            out.append(f"    assert r.{field} == {val}\n")
        out.append(f"    assert r.grid_present == {str(a[0]==6 and a[1]==1).lower()}\n")
        out.append("}\n")
    return "".join(out)
if __name__=="__main__":
    # CI reference verification is read-only. Source fixture values remain explicitly hand-specified.
    validate()
    root=Path(__file__).resolve().parents[1]
    fixtures=root/"fixtures/sunspec-meter-role-v1.json"
    native=root/"research/sunspec-meter-core/main.blood"
    assert json.loads(fixtures.read_text())==V, "shared vectors differ from independent expected values"
    actual=native.read_text()
    assert actual[actual.index('test "meter_'):]==render(), "native tests differ from shared vectors"
    print("Exact independent fixture JSON and generated Blood tests verified")
