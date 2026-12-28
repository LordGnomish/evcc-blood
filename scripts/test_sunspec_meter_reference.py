from dataclasses import replace
from decimal import Decimal
import unittest
from sunspec_meter_reference import *
class TestMeter(unittest.TestCase):
    def fixture(self,model=203,role=None,word=1234,sf=0):
        sha,size,field,scale,_,unit,expected_role=SCHEMAS[model]
        b=Binding("synthetic-src","synthetic-meter","synthetic-fw",sha,model,0,size,"a"*64,"b"*64)
        p=Profile(b,role or expected_role,1000,10,1 if model==203 else None,model==713)
        s=Observation(b,True,True,field,scale,unit,word,sf,5,100,"synthetic-capture","synthetic-capture")
        return p,s
    def check_denied(self,p,s,status,now=100,cursor=None):
        self.assertEqual(admit(p,s,now,cursor),Result(status))
    def test_grid_positive_import(self):
        p,s=self.fixture()
        r=admit(p,s,100)
        self.assertEqual((r.status,r.value,r.grid_import_w,r.grid_export_w),(Status.QUALIFIED_SYNTHETIC,Decimal(1234),Decimal(1234),Decimal(0)))
    def test_grid_negative_export(self):
        p,s=self.fixture(word=65536-321,sf=65535)
        r=admit(p,s,100)
        self.assertEqual((r.value,r.grid_import_w,r.grid_export_w),(Decimal("-32.1"),Decimal(0),Decimal("32.1")))
    def test_grid_reverse_commissioned_orientation(self):
        p,s=self.fixture()
        r=admit(replace(p,grid_import_sign=-1),s,100)
        self.assertEqual((r.grid_import_w,r.grid_export_w),(Decimal(0),Decimal(1234)))
    def test_grid_zero_not_missing(self):
        p,s=self.fixture(word=0)
        self.assertEqual(admit(p,s,100).value,Decimal(0))
    def test_grid_direction_requires_explicit(self):
        p,s=self.fixture()
        for v in (None,0,2,True,False):
            with self.subTest(v=v): self.check_denied(replace(p,grid_import_sign=v),s,Status.UNVERIFIED)
    def test_model701_never_grid(self):
        p,s=self.fixture(701,word=65536-321)
        r=admit(p,s,100)
        self.assertEqual(r.value,Decimal(-321))
        self.assertEqual(r.role,Role.INVERTER)
        self.assertIsNone(r.grid_import_w); self.assertIsNone(r.grid_export_w)
        self.check_denied(replace(p,role=Role.GRID,grid_import_sign=1),s,Status.UNSUPPORTED)
    def test_model203_not_inverter(self):
        p,s=self.fixture()
        self.check_denied(replace(p,role=Role.INVERTER,grid_import_sign=None),s,Status.UNSUPPORTED)
    def test_battery_soc_only(self):
        p,s=self.fixture(713,word=755,sf=65535)
        r=admit(p,s,100)
        self.assertEqual((r.value,r.unit,r.role),(Decimal("75.5"),"Pct",Role.BATTERY_SOC))
        self.assertIsNone(r.grid_import_w); self.assertIsNone(r.grid_export_w)
        self.check_denied(p,replace(s,field="W",unit="W"),Status.UNSUPPORTED)
    def test_battery_actual_presence_required_even_at_zero(self):
        p,s=self.fixture(713,word=0)
        self.check_denied(replace(p,battery_present=False),s,Status.UNVERIFIED)
        self.assertEqual(admit(p,s,100).value,Decimal(0))
    def test_battery_semantic_percentage(self):
        p,s=self.fixture(713,word=101)
        self.check_denied(p,s,Status.INVALID)
    def test_type_specific_sentinels(self):
        for model,value in ((203,0x8000),(701,0x8000),(713,0xffff)):
            p,s=self.fixture(model,word=value)
            self.check_denied(p,s,Status.MISSING)
            self.check_denied(p,replace(s,value_word=1,scale_word=0x8000),Status.MISSING)
        p,s=self.fixture(203,word=0xffff)
        self.assertEqual(admit(p,s,100).value,Decimal(-1))
    def test_scale_limits(self):
        for raw in (11,65536-11):
            p,s=self.fixture(sf=raw)
            self.check_denied(p,s,Status.INVALID)
        for exponent in (-10,10):
            p,s=self.fixture(word=32767,sf=exponent%65536)
            self.assertEqual(admit(p,s,100).value,Decimal(32767).scaleb(exponent))
    def test_no_invented_physical_power_bound(self):
        p,s=self.fixture(word=32767,sf=10)
        self.assertEqual(admit(p,s,100).value,Decimal("327670000000000"))
    def test_binding_mismatch(self):
        p,s=self.fixture()
        for k,v in (("source","synthetic-other"),("device","synthetic-other"),("firmware","synthetic-other"),("schema_blob","x"),("model",701),("occurrence",1),("payload_words",1),("topology_evidence","c"*64),("commissioning_evidence","c"*64)):
            with self.subTest(k=k): self.check_denied(p,replace(s,binding=replace(s.binding,**{k:v})),Status.UNVERIFIED)
    def test_unverified_schema_or_length(self):
        p,s=self.fixture()
        for k,v in (("schema_blob","x"),("payload_words",104),("payload_words",106)):
            b=replace(p.binding,**{k:v})
            self.check_denied(replace(p,binding=b),replace(s,binding=b),Status.UNVERIFIED)
    def test_unverified_topology_or_identity(self):
        p,s=self.fixture()
        for k,v in (("commissioning_evidence","0"*64),("topology_evidence","no"),("source","real-device")):
            b=replace(p.binding,**{k:v})
            self.check_denied(replace(p,binding=b),replace(s,binding=b),Status.UNVERIFIED)
        self.check_denied(None,s,Status.UNVERIFIED)
    def test_unsupported_model(self):
        p,s=self.fixture()
        b=replace(p.binding,model=213)
        self.check_denied(replace(p,binding=b),replace(s,binding=b),Status.UNSUPPORTED)
    def test_scan_and_absence(self):
        p,s=self.fixture()
        self.check_denied(p,replace(s,scanned_ok=False),Status.INVALID)
        self.check_denied(p,replace(s,target_present=False),Status.MISSING)
    def test_field_unit_and_capture(self):
        p,s=self.fixture()
        for k,v in (("field","WphA"),("scale_field","V_SF"),("unit","kW")):
            self.check_denied(p,replace(s,**{k:v}),Status.UNSUPPORTED)
        self.check_denied(p,replace(s,scale_capture="synthetic-other"),Status.UNVERIFIED)
    def test_expiry_temporal_boundaries(self):
        p,s=self.fixture()
        self.assertEqual(admit(p,s,110).status,Status.QUALIFIED_SYNTHETIC)
        self.check_denied(p,s,Status.EXPIRED,111)
        self.check_denied(replace(p,expires_at=100),s,Status.EXPIRED)
        self.check_denied(p,replace(s,sample_time=101),Status.INVALID)
        self.check_denied(p,s,Status.INVALID,now=True)
    def test_replay_cursor(self):
        p,s=self.fixture()
        self.check_denied(p,s,Status.REPLAY,cursor=5)
        self.check_denied(p,s,Status.REPLAY,cursor=6)
        self.assertEqual(admit(p,s,100,4).sequence,5)
    def test_word_type_missing_invalid(self):
        p,s=self.fixture()
        self.check_denied(p,replace(s,value_word=None),Status.MISSING)
        for v in (-1,65536,1.0,True,"1"):
            self.check_denied(p,replace(s,value_word=v),Status.INVALID)
if __name__=="__main__": unittest.main(verbosity=2)
