"""Thread-safe user-owned versioned admission ledger; no browser/model imports."""
import copy,threading,time
from .contracts import ContractError,require,validate_operations,canonical,safe_goal
def now():return time.perf_counter_ns()
class TicketLedger:
    def __init__(self,goal,lease_seconds=120,max_actions=24,max_tickets=96,validator=validate_operations):
        self.validator=validator;self.lock=threading.RLock();self.goal=safe_goal(goal);self.version=1;self.lease_ns=int(lease_seconds*1e9);self.max_actions=max_actions;self.max_tickets=max_tickets
        self.tickets={};self.queue=[];self.checking=None;self.inflight=None;self.proposal=None;self.seq=0;self.propseq=0;self.enabled=False;self.credits=0;self.cancelled=False;self.halted=False;self.admissions=0;self.verified=0;self.events=[];self.last_error=None
    def _event(self,kind,**k):
        r={'kind':kind,'actualNs':now(),'version':self.version}|k;self.events.append(r);return r
    def _ticket(self,op,origin,retained=None):
        require(self.seq<self.max_tickets,'Session ticket budget exhausted')
        self.seq+=1;st=now();q={'id':f'T{self.seq:03d}','version':self.version,'operation':copy.deepcopy(op),'origin':origin,'olderTicketId':retained,'authorizedNs':st,'expiresNs':st+self.lease_ns,'status':'queued'};self.tickets[q['id']]=q;self.queue.append(q['id']);return q
    def snapshot(self):
        with self.lock:
            def item(i):return copy.deepcopy(self.tickets.get(i)) if i else None
            return {'version':self.version,'goal':self.goal,'cancelled':self.cancelled,'halted':self.halted,'running':self.enabled,'credits':self.credits,'admissions':self.admissions,'verified':self.verified,'maxActions':self.max_actions,'proposal':copy.deepcopy(self.proposal),'pending':[item(i) for i in self.queue if self.tickets[i]['status']=='queued'],'checking':item(self.checking),'inflight':item(self.inflight),'recentTickets':copy.deepcopy(list(self.tickets.values())[-35:]),'events':copy.deepcopy(self.events[-70:]),'lastError':self.last_error}
    def propose(self,operations,version,origin='manual',goal=None):
        ops=self.validator(operations)
        with self.lock:
            require(not self.cancelled and not self.halted,'Session is cancelled or halted; explicit new session/revision required')
            require(version==self.version,'Stale proposal version')
            if goal is not None:
                new=safe_goal(goal)
                require(new==self.goal,'Goal changed: use explicit Revise before preparing new operations')
            self.propseq+=1;self.proposal={'id':f'P{self.propseq:03d}','version':self.version,'origin':origin,'operations':ops,'createdNs':now()}
            self._event('proposal_prepared',proposalId=self.proposal['id'],origin=origin,count=len(ops))
            return copy.deepcopy(self.proposal)
    def authorize(self,proposal_id,version):
        with self.lock:
            p=self.proposal
            require(not self.cancelled and not self.halted and version==self.version and p and p['id']==proposal_id and p['version']==self.version,'No matching current pending proposal')
            active=[q for q in self.tickets.values() if q['version']==self.version and q['status'] in ('queued','checking','admitted','verified')]
            existing={canonical(q['operation']) for q in active}
            require(not any(canonical(x) in existing for x in p['operations']),'Exact duplicate active or already verified operation')
            require(self.seq+len(p['operations'])<=self.max_tickets,'Session ticket budget exhausted')
            require(self.admissions+sum(1 for q in active if q['status'] in ('queued','checking'))+len(p['operations'])<=self.max_actions,'Physical action budget would be exceeded')
            ids=[self._ticket(op,p['origin'])['id'] for op in p['operations']]
            self._event('user_authorized_exact_contract',proposalId=p['id'],ticketIds=ids,origin=p['origin'])
            self.proposal=None
            return ids
    def start(self,step=False):
        with self.lock:
            require(not self.cancelled and not self.halted,'Session cancelled or halted')
            require(self.queue or self.checking or self.inflight,'No authorized pending actions')
            require(self.admissions<self.max_actions,'Action budget exhausted')
            self.enabled=True;self.credits=1 if step else None;self.last_error=None
            self._event('user_step' if step else 'user_run')
    def pause(self):
        with self.lock:self.enabled=False;self.credits=0;return self._event('user_pause')
    def _invalidate(self,kind,goal,retain,run_retained):
        with self.lock:
            require(not self.halted,'An unverifiable state requires closing this session')
            require(type(retain)==list and all(type(i)==str for i in retain) and len(retain)==len(set(retain)),'Stable ticket IDs must be a unique list')
            eligible={i:q for i,q in self.tickets.items() if q['version']==self.version and q['status'] in ('queued','checking') and now()<=q['expiresNs']}
            require(all(i in eligible for i in retain),'One selected stable ticket is no longer pending; refresh and retry')
            require(self.seq+len(retain)<=self.max_tickets,'Session ticket budget exhausted')
            retained=[eligible[i] for i in retain]
            # Preserve original queue order, not checkbox click order.
            retained.sort(key=lambda q:int(q['id'][1:]))
            event_received=now();previous=self.version;prior_inflight=self.inflight
            revoked=[]
            for q in self.tickets.values():
                if q['version']==previous and q['status'] in ('queued','checking'):
                    q['status']='revoked';q['invalidatedNs']=event_received;revoked.append(q['id'])
            self.queue=[];self.proposal=None;self.version+=1;self.goal=goal;self.cancelled=kind=='user_cancel';self.enabled=False;self.credits=0
            new=[]
            for q in retained:new.append(self._ticket(q['operation'],'explicit_user_retention',q['id'])['id'])
            if run_retained and new and not self.cancelled:self.enabled=True;self.credits=None
            return self._event(kind,previousVersion=previous,receivedNs=event_received,invalidatedNs=now(),invalidatedOldTicketIds=revoked,reticketedIds=new,retainedFrom=[q['id'] for q in retained],alreadyAdmittedTicketMayComplete=prior_inflight,goal=self.goal)
    def revise(self,goal,retain_ids,run_retained=True):
        return self._invalidate('user_revision',safe_goal(goal),retain_ids,run_retained)
    def cancel(self):
        # Cancellation always revokes; cannot re-arm from a reply.
        with self.lock:
            if self.halted:
                self.cancelled=True;self.enabled=False;return self._event('user_cancel_halted')
            return self._invalidate('user_cancel',self.goal,[],False)
    def dispatch(self):
        with self.lock:
            if self.cancelled or self.halted or not self.enabled or self.credits==0 or self.inflight or self.checking:return None
            if self.admissions>=self.max_actions:self.enabled=False;self.last_error='Session action budget exhausted';return None
            while self.queue:
                i=self.queue.pop(0);q=self.tickets[i]
                if q['status']!='queued' or q['version']!=self.version:continue
                if now()>q['expiresNs']:
                    q['status']='expired';self.enabled=False;self.last_error='Ticket expired; explicit revision/authorization required';self._event('ticket_expired',ticketId=i);return None
                q['status']='checking';q['checkStartedNs']=now();self.checking=i;return copy.deepcopy(q)
            self.enabled=False;self.credits=0;return None
    def admit(self,ticket_id,version):
        # Actual irreversible macro boundary. Never take browser input in this lock.
        with self.lock:
            q=self.tickets.get(ticket_id)
            require(q is not None and self.checking==ticket_id and q['status']=='checking' and q['version']==self.version==version and not self.cancelled and not self.halted and self.enabled and self.credits!=0 and now()<=q['expiresNs'] and self.admissions<self.max_actions,'Ticket is not currently authorized at actual input boundary')
            t=now();q['status']='admitted';q['admissionNs']=t;self.checking=None;self.inflight=ticket_id;self.admissions+=1
            self._event('physical_macro_admitted',ticketId=ticket_id,admissionNs=t)
            return t
    def finish(self,ticket_id,record):
        with self.lock:
            q=self.tickets[ticket_id];admitted=self.inflight==ticket_id;checking=self.checking==ticket_id
            if admitted:self.inflight=None
            if checking:self.checking=None
            if admitted:
                q['status']='verified' if record.get('ok') else 'failed';q['completedNs']=now()
                if record.get('ok'):self.verified+=1
                else:
                    self.enabled=False;self.credits=0;self.last_error=record.get('reason','Physical action verification failed')
                if q['version']==self.version and isinstance(self.credits,int):
                    self.credits=max(0,self.credits-1)
                    if self.credits==0:self.enabled=False
                if record.get('haltedUnverifiedPhysicalChange'):
                    self.halted=True;self.enabled=False;self.credits=0
                    for z in self.tickets.values():
                        if z['status'] in ('queued','checking'):z['status']='revoked'
                    self.queue=[];self.proposal=None
            elif q['status']=='checking':
                # Pause while still checking: no mutation admitted, return the intact lease.
                if not self.enabled and q['version']==self.version and not self.cancelled and not self.halted and now()<=q['expiresNs']:
                    q['status']='queued';self.queue.insert(0,q['id'])
                else:
                    q['status']='blocked';self.enabled=False;self.last_error=record.get('reason','Guard denied before input')
            # A revised/cancelled checking ticket remains revoked; never requeue.
            self._event('macro_finished',ticketId=ticket_id,admitted=admitted,verified=bool(record.get('ok') and admitted),endStatus=q['status'],afterVersionChange=q['version']!=self.version)
            return copy.deepcopy(q)
