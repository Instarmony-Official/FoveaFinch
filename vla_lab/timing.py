"""Numeric distribution without importing model libraries."""
import statistics
def dist(a):
    a=sorted(a)
    if not a:return {"n":0}
    def q(x):
        i=(len(a)-1)*x; lo=int(i);hi=min(lo+1,len(a)-1)
        return round(a[lo]+(a[hi]-a[lo])*(i-lo),3)
    return {"n":len(a),"mean":round(statistics.mean(a),3),"p50":q(.5),"p95":q(.95),"max":round(a[-1],3)}
