"""Load a *fresh, private* instance of the unmodified upstream MDPIBT.py.

Each call executes oneshot/MD-PIBT/MDPIBT.py into a new module object, so
in-memory instrumentation of one instance never leaks into another and the
file on disk is never touched.
"""
import hashlib
import importlib.util
import os
import itertools

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ORIGINAL_PATH = os.path.join(REPO, "oneshot", "MD-PIBT", "MDPIBT.py")
# sha256 of MDPIBT.py at baseline commit 650da4d (checked on every load).
ORIGINAL_SHA256 = "b6087b1c679baffeb760c2b198293d4ba561a2ed3ad70b9487a577922eb1a11e"

_counter = itertools.count()


def original_sha256():
    with open(ORIGINAL_PATH, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_original():
    name = f"mdpibt_original_{next(_counter)}"
    spec = importlib.util.spec_from_file_location(name, ORIGINAL_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def assert_original_untouched():
    h = original_sha256()
    if h != ORIGINAL_SHA256:
        raise RuntimeError(f"upstream MDPIBT.py changed: {h} != {ORIGINAL_SHA256}")
