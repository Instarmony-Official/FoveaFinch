"""Integrity tests on tiny synthetic bytes, never actual model/Library data."""
import copy,hashlib,json,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from . import transfer_parts as t

def fake_manifest():
    rows=[];offset=0
    for i in range(t.COUNT):
        n=min(t.PART_BYTES,t.TOTAL-offset)
        rows.append({"index":i+1,"offset":offset,"bytes":n,"file":t.part_name(i),"sha256":"a"*64})
        offset+=n
    return {"schema":"foveafinch-official-weight-parts-v1","repo":t.SPEC["repo"],"revision":t.SPEC["revision"],
            "totalBytes":t.TOTAL,"officialLfsSha256":t.FULL_SHA,"partBytes":t.PART_BYTES,"parts":rows}
class ManifestTests(unittest.TestCase):
    def test_production_fixed_shape(self):
        m=fake_manifest();rows=t.validate_manifest(m)
        self.assertEqual(len(rows),17)
        self.assertEqual(rows[-1]["bytes"],67106648)
        self.assertEqual(sum(x["bytes"] for x in rows),2214590296)
        self.assertTrue(all(r["bytes"]<=250_000_000 for r in rows))
    def test_bad_manifests(self):
        base=fake_manifest();bad=[None,{},[],dict(base,schema="fake"),dict(base,repo="other"),dict(base,revision="other"),dict(base,totalBytes=1),dict(base,officialLfsSha256="0"*64),dict(base,partBytes=1),dict(base,parts=[])]
        for k,v in [("offset",1),("index",2),("index",True),("bytes",250_000_001),("file","../model.safetensors"),("file","C:/private"),("sha256","invalid"),("sha256",None)]:
            m=copy.deepcopy(base);m["parts"][0][k]=v;bad.append(m)
        m=copy.deepcopy(base);m["parts"][1]["offset"]=0;bad.append(m)
        m=copy.deepcopy(base);m["parts"]=m["parts"][:-1];bad.append(m)
        for m in bad:
            with self.subTest(m=str(m)[:90]):self.assertRaises(ValueError,t.validate_manifest,m)
        print("Rejected malformed official segment manifests",len(bad))

class SyntheticAssemblyTests(unittest.TestCase):
    def setUp(self):
        proof=t.ROOT/"proof/vla-shadow"
        proof.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=proof)
        self.base=Path(self.temp.name)
        self.data=bytes(range(63))
        self.full=hashlib.sha256(self.data).hexdigest()
        self.src=self.base/"synthetic.bin";self.src.write_bytes(self.data)
        self.parts=self.base/"parts";self.cache=self.base/"cache"
        self.spec={"repo":"test-only","revision":"testonly","files":{"model.safetensors":(63,"sha256",self.full)}}
        self.patcher=patch.multiple(t,SPEC=self.spec,TOTAL=63,FULL_SHA=self.full,PART_BYTES=16,COUNT=4,PREFIX="synthetic-test",CACHE=self.cache)
        self.patcher.start()
    def tearDown(self):
        self.patcher.stop();self.temp.cleanup()
    def test_split_then_reassemble_exact_synthetic(self):
        m=t.make_parts(self.src,self.parts)
        self.assertEqual([r["bytes"] for r in m["parts"]],[16,16,16,15])
        self.assertEqual(t.read_manifest(self.parts/"parts-manifest.json"),m)
        dst=t.assemble(m,self.parts)
        self.assertEqual(dst.read_bytes(),self.data)
        self.assertEqual(t.assemble(m,self.parts),dst)
    def test_bad_part_stops_before_promotion(self):
        m=t.make_parts(self.src,self.parts)
        p=self.parts/m["parts"][1]["file"]
        p.write_bytes(b"x"*16)
        with self.assertRaises(ValueError):t.assemble(m,self.parts)
        self.assertFalse((self.cache/"08b/model.safetensors").exists())
    def test_forged_perpart_manifest_cannot_promote_wrong_fullhash(self):
        m=t.make_parts(self.src,self.parts)
        p=self.parts/m["parts"][0]["file"];p.write_bytes(b"x"*16)
        m["parts"][0]["sha256"]=hashlib.sha256(b"x"*16).hexdigest()
        with self.assertRaises(ValueError):t.assemble(m,self.parts)
        self.assertFalse((self.cache/"08b/model.safetensors").exists())
    def test_stop_and_absolute_deadline_prevent_assembly(self):
        m=t.make_parts(self.src,self.parts)
        stop=self.base/"STOP";stop.write_text("stop")
        with self.assertRaises(InterruptedError):t.assemble(m,self.parts,stop=stop)
        with self.assertRaises(TimeoutError):t.assemble(m,self.parts,deadline=time.time()-1)
        self.assertFalse((self.cache/"08b/model.safetensors").exists())
    def test_unverified_existing_checkpoint_not_overwritten(self):
        m=t.make_parts(self.src,self.parts)
        d=self.cache/"08b";d.mkdir(parents=True);p=d/"model.safetensors";p.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):t.assemble(m,self.parts)
        self.assertEqual(p.read_bytes(),b"existing")
if __name__=="__main__":unittest.main(verbosity=2)
