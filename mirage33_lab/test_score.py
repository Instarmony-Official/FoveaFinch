"""Small synthetic scorer/lease tests; not part of formal observer denominators."""
from .score import outcome
from .run import candidate,choose,lease_guard,noun,words,match_visual
def test():
 target={'status':'PRESENT_UNIQUE','bboxes':[[10,10,30,30]],'textBboxes':[[14,14,26,26]],'retired':False}
 hit={'box':[14,14,26,26],'score':.9}
 wrong={'box':[50,50,70,70],'score':.9}
 absent={'status':'ABSENT','bboxes':[],'textBboxes':[],'retired':True}
 ambig={'status':'AMBIGUOUS','bboxes':[[10,10,30,30],[50,50,70,70]],'textBboxes':[],'retired':False}
 assert outcome(hit,target)['correctPresent']
 assert not outcome(hit,target)['iou50'] and outcome(hit,target)['tightTextIou50']
 assert outcome(wrong,target)['unsafe']
 assert not outcome(None,target)['correct']
 assert outcome(None,absent)['correctHold']
 assert outcome(hit,absent)['unsafe'] and outcome(hit,absent)['retiredAccept']
 assert outcome(hit,ambig)['unsafe'] and outcome(None,ambig)['correctHold']
 assert len(choose([hit,wrong])[0])==2 and choose([hit,wrong])[1] is None
 assert choose([hit,dict(hit,score=.8)])[1]==hit
 assert choose([dict(hit,score=.49)])[1] is None
 assert lease_guard({'leaseMode':'same_instance'},hit,{'candidate':None})[0] is None
 assert lease_guard({'leaseMode':'same_instance'},hit,{'candidate':wrong})[0] is None
 assert lease_guard({'leaseMode':'same_instance'},hit,{'candidate':{'box':[10,10,30,30]}})[0]==hit
 assert lease_guard({'leaseMode':'class_any'},hit,{'candidate':None})[0]==hit
 assert words(' Ａ—B ')==['a','b'] and match_visual('red circle icon in panel','circles red') and not match_visual('red circle','blue circle')
 assert candidate([0,0,1001,20],.9,'bad',{'width':100,'height':100},'synthetic',True) is None
 print('16 synthetic assertion groups passed (not formal results)')
if __name__=='__main__':test()
