# Testing SYNWAVE-CORE

```bash
python -m unittest discover -s tests -v
```

The tests run on a computer without dependencies. Every schema has vectors in `schemas/conformance` that must be accepted and refused; the model tables are compared with the files exported from them; `test_openapi.py` and `test_asyncapi.py` check the API descriptions; `test_fuzz.py` feeds damaged envelopes with a fixed seed.

Other repositories check themselves against these contracts. A pass says nothing about hardware.
