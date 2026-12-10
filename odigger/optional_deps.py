from __future__ import annotations

# The HTTP check engine needs `requests`. Everything that does not touch
# the network (username/proxy validation, variation and candidate
# generation, the offline sandbox) works without it, so the import is
# optional and guarded.

try:
    import requests  # noqa: F401
    import urllib3
    urllib3.disable_warnings(
        urllib3.exceptions.InsecureRequestWarning)
    HAVE_REQ = True
except ImportError:
    requests = None
    HAVE_REQ = False
