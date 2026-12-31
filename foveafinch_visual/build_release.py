"""Build reproducible small Visual Studio source ZIP from an explicit Git tree.

No existing venv, upstream assets, weights, research videos, user files or
private provider config enter the release bundle. Use only Git object bytes.
"""
import argparse, hashlib,io,json,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SINGLE=[
 'LICENSE','NOTICE','SECURITY.md','.gitignore','Open-FoveaFinch-Visual.cmd','Setup-FoveaFinch-Visual.cmd','Install-FoveaFinch-Visual.py',
 'foveafinch_sdk/__init__.py','foveafinch_sdk/model_config.py','foveafinch_sdk/contracts.py','foveafinch_sdk/ledger.py','foveafinch_sdk/test_ledger.py','foveafinch_sdk/test_model_config.py',
 'foveafinch_visual/__init__.py','foveafinch_visual/__main__.py','foveafinch_visual/contracts.py','foveafinch_visual/anchors.py','foveafinch_visual/app.py','foveafinch_visual/executor.py','foveafinch_visual/session.py','foveafinch_visual/panel.py','foveafinch_visual/test_safety.py','foveafinch_visual/test_export.py',
 'diagram30_lab/__init__.py','diagram30_lab/host.py','diagram30_lab/vision.py',
 'editor_lab/__init__.py','editor_lab/host.py','editor_lab/pixels.py',
 'miniwob_lab/__init__.py','miniwob_lab/vision.py','sheet_lab/__init__.py','sheet_lab/api_runtime.py',
 'docs/visual39/author-tasks/tool-library-handoff/task.json','docs/visual39/author-tasks/tool-library-handoff/starter.drawio',
 'docs/visual39/author-tasks/donation-intake/task.json','docs/visual39/author-tasks/donation-intake/starter.png',
 'docs/visual40/ALPHA_THIRD_PARTY.md','docs/visual40/handoff/handoff.json','docs/visual40/handoff/diagram/task.json','docs/visual40/handoff/diagram/starter.drawio',
 'docs/visual40/handoff/raster/task.json','docs/visual40/handoff/raster/starter.png',
]
TREES=['foveafinch_sdk/visual_web','editor_lab/anchors','docs/visual40/release-lock','docs/visual40/release-licenses']
ALIASES={'README.md':'docs/visual40/ALPHA_QUICKSTART.md'}
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
def sha(b):return hashlib.sha256(b).hexdigest()
def build(ref,out):
    ref=git('rev-parse','--verify',ref+'^{commit}').decode().strip();out=Path(out).resolve();assert not out.exists(),'Never replace a release bundle'
    names=set(SINGLE)
    for t in TREES:
        names.update(git('ls-tree','-r','--name-only',ref,'--',t).decode().splitlines())
    assert all('.tools/' not in n and '.env' not in n and '__pycache__' not in n for n in names)
    files={n:git('show',ref+':'+n) for n in names}
    for dest,n in ALIASES.items():files[dest]=git('show',ref+':'+n)
    files['SOURCE_REVISION.txt']=(ref+'\n').encode('ascii')
    files['SOURCE_MANIFEST.sha256']=''.join(sha(files[n])+'  '+n+'\n' for n in sorted(files)).encode('ascii')
    out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(out,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=(0o100644<<16);z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return {'sourceCommit':ref,'zipSha256':sha(out.read_bytes()),'zipBytes':out.stat().st_size,'sourceManifestSha256':sha(files['SOURCE_MANIFEST.sha256']),'exactFileCount':len(files),'noThirdPartyAssetArchives':True,'noModelProviderConfig':True}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ref',required=True);p.add_argument('--out',required=True,type=Path);a=p.parse_args();print(json.dumps(build(a.ref,a.out),indent=2))
