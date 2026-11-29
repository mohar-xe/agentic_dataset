"""Backward-compatible shim: use `legal_amr.examples` instead. Everything still present."""
import legal_amr.examples as _impl
globals().update({k: v for k, v in vars(_impl).items() if k not in ('__name__','__file__','__package__','__builtins__','__loader__','__spec__','__doc__','__path__')})
