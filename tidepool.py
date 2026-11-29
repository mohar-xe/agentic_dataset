"""Backward-compatible shim: use `legal_amr.tidepool` instead. Everything still present."""
import legal_amr.tidepool as _impl
globals().update({k: v for k, v in vars(_impl).items() if k not in ('__name__','__file__','__package__','__builtins__','__loader__','__spec__','__doc__','__path__')})
if __name__ == "__main__":
    import runpy
    runpy.run_module('legal_amr.tidepool', run_name='__main__')
