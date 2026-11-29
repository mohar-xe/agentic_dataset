"""Backward-compatible shim: use `legal_amr.legal_schema` instead. Everything still present."""
import legal_amr.legal_schema as _impl
globals().update({k: v for k, v in vars(_impl).items() if k not in ['__builtins__', '__doc__', '__file__', '__loader__', '__name__', '__package__', '__path__', '__spec__']})
