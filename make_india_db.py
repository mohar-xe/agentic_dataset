"""Backward-compatible shim: use `legal_amr.make_india_db` instead. Everything still present."""
import legal_amr.make_india_db as _impl
globals().update({k: v for k, v in vars(_impl).items() if k not in ['__builtins__', '__doc__', '__file__', '__loader__', '__name__', '__package__', '__path__', '__spec__']})
if __name__ == "__main__":
    main()
