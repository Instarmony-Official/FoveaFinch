"""Optional explicit local text planner configuration, independent of old lab SDKs."""
from dataclasses import dataclass,field
import os,re
from sheet_lab.api_runtime import ApiRuntime
from .contracts import require
PUBLIC_DEFAULT='configured local Max model'

def hidden_public(text):
    require(isinstance(text,str) and re.fullmatch(r'[A-Za-z0-9 ._()+-]{1,80}',text) and not text.lower().startswith('sk-'),'Use a short public model display label, never credentials/URL')
    return text

@dataclass(frozen=True)
class ModelConfig:
    base: str=field(repr=False)
    model: str=field(repr=False)
    key: str=field(repr=False)
    public_name: str=PUBLIC_DEFAULT
    max_calls: int=4
    timeout_seconds: int=110
    def __post_init__(self):
        hidden_public(self.public_name);require(type(self.max_calls)==int and 1<=self.max_calls<=12,'Model request cap must be 1 to 12')
        require(type(self.timeout_seconds)==int and 5<=self.timeout_seconds<=110,'Timeout must be 5 to 110 seconds')
        # ApiRuntime enforces only explicit loopback HTTP; constructor performs no request.
        ApiRuntime(self.base,self.model,self.key,self.public_name,effort='max')
    @classmethod
    def from_env(cls,max_calls=4):
        return cls(os.environ.get('FOVEA_API_BASE',''),os.environ.get('FOVEA_API_MODEL',''),os.environ.get('FOVEA_API_KEY',''),os.environ.get('FOVEA_PUBLIC_MODEL',PUBLIC_DEFAULT),max_calls)
