"""Actual native Mirage on CPU, no network or user GUI control."""
import os,sys,time,math,json
import psutil
from .prepare import CACHE,prepare,PY_VERSION
import numpy as np
# Fixed before formal new GUI corpus. Include descriptions but not masks.
OPTIONS={'sections':['objects','text'],'fields':['bbox','score','description','position'],'conf':.30,'text_conf':.30,'max_objects':40,'max_text_lines':80,'max_tokens':320}
class NativeMirage:
 def __init__(self,threads=8):
  if threads not in (2,4,8):raise ValueError('bounded CPU thread set')
  self.meta=prepare(False);sys.path.insert(0,str(CACHE/'client'))
  os.environ.update(CACTUS_LIB_PATH=str((CACHE/'libcactus.dll').resolve()),CACTUS_MIRAGE_WEIGHTS=str((CACHE/'mirage.cact').resolve()),HF_HUB_OFFLINE='1',CACTUS_TELEMETRY='0',DO_NOT_TRACK='1')
  import cactus
  if cactus.__version__!=PY_VERSION or not __import__('pathlib').Path(cactus.__file__).resolve().is_relative_to((CACHE/'client').resolve()):raise RuntimeError('Client provenance mismatch')
  cactus.set_threads(threads);t=time.perf_counter_ns();self.model=cactus.Mirage(weights=str((CACHE/'mirage.cact').resolve()));self.threads=threads;self.meta|={'actualRequestedThreads':threads,'actualLoadMs':(time.perf_counter_ns()-t)/1e6,'cpuOnly':True,'actualNativeModelLoaded':True,'decodeOptions':OPTIONS}
 def infer(self,rgb):
  if rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3:raise ValueError('Require RGB uint8')
  p=psutil.Process();c=p.cpu_times();t=time.perf_counter_ns();r=self.model.describe(np.ascontiguousarray(rgb),**OPTIONS)
  wall=(time.perf_counter_ns()-t)/1e6;c2=p.cpu_times()
  if not isinstance(r,dict):raise RuntimeError('Unexpected native output')
  return r,{'actualNativeInferenceMs':wall,'actualProcessUserSystemCpuMs':1000*((c2.user+c2.system)-(c.user+c.system)),'actualRssBytesAfter':p.memory_info().rss,'actualNativeForward':True}
