# TRINETHRA Backend Application
import sys

# On Windows local development, ensure system site-packages precedes local vendored Linux .so libraries
if sys.platform == "win32":
    for p in list(sys.path):
        if "site-packages" in p:
            sys.path.remove(p)
            sys.path.insert(0, p)
            break
