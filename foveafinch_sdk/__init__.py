"""FoveaFinch experimental pixel-only local SDK (legacy DiagramSession lazy)."""
__version__ = "0.1.0-preview"
from .model_config import ModelConfig
from .contracts import validate_operations, ContractError
__all__ = ["DiagramSession", "ModelConfig", "validate_operations", "ContractError"]
def __getattr__(name):
    if name == "DiagramSession":
        from .session import DiagramSession
        return DiagramSession
    raise AttributeError(name)
