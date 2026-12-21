"""Local workspace SDK."""
from .workspace import Answer, Cortex
from .providers import Ollama, Reply

__all__ = ["Cortex", "Answer", "Ollama", "Reply", "Runtime"]

def __getattr__(name):
    if name=="Runtime":
        from .runtime import Runtime
        return Runtime
    raise AttributeError(name)
