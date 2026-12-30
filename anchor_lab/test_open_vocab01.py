"""Static scope and candidate safeguards: no input actuator exists."""
from .run_open_vocab01 import select
from .test_event01 import fault_matrix
def main():
    z={'candidateId':0,'rawClassActive':True,'box':[300.,240.,340.,285.],'score':.8}
    assert select([z],True,True)[0]==[0]
    assert select([z],False,True)[0]==[]
    assert select([z],False,False)[0]==[]
    for b in ([0,0,20,20],[5,120,40,160],[300,119,340,150],[930,300,956,350],[300,610,350,631],[300,240,300,250],[-1,200,30,250],[300,240,float('nan'),285]):
        assert not select([z|{'box':b}],True,True)[0]
    for q in (z|{'candidateId':1,'rawClassActive':False,'score':.85},z|{'candidateId':1,'rawClassActive':False,'score':.8}):
        assert not select([z,q],True,True)[0]
    assert select([z,z|{'candidateId':1,'rawClassActive':False,'score':.1}],True,True)[0]==[0]
    assert select([z,z|{'candidateId':1,'rawClassActive':False,'score':.9,'box':[500,500,520,520]}],True,True)[0]==[0]
    assert not select([z|{'rawClassActive':False}],True,True)[0]
    many=[z|{'candidateId':i,'score':1-i*.01} for i in range(12)]
    assert len(select(many,True,True)[0])==8 and not select(many,False,True)[0]
    f=fault_matrix();assert len(f)>=30 and all(z['passed'] and not z['illegalActualInput'] for z in f)
    print('Static scope/edge/negative/budget safeguards passed; existing ROI/event actual virtual fault checks',len(f),'passed. No native input.')
if __name__=='__main__':main()
