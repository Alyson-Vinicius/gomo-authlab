"""Keep pytest data and logs separate from the demonstration."""
import os
import tempfile

_tmp = tempfile.TemporaryDirectory(prefix="authlab-tests-")
os.environ["AUTHLAB_DATA_DIR"] = _tmp.name
