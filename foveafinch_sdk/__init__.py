"""FoveaFinch experimental pixel-only diagram editing SDK."""
__version__ = "0.1.0-preview"
from .session import DiagramSession, ModelConfig
from .contracts import validate_operations, ContractError
__all__ = ["DiagramSession", "ModelConfig", "validate_operations", "ContractError"]
