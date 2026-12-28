import os
import sys

# On Windows local development, ensure system site-packages precedes local vendored Linux .so libraries
if sys.platform == "win32":
    for p in sys.path:
        if "site-packages" in p:
            sys.path.remove(p)
            sys.path.insert(0, p)
            break

import uvicorn

if __name__ == "__main__":
    # Get port assigned by Catalyst, defaulting to 8000 for local fallback
    port_str = os.environ.get("X_ZOHO_CATALYST_LISTEN_PORT")
    if port_str:
        port = int(port_str)
    else:
        port = 8000

    print(f"Starting TRINETHRA FastAPI Backend on port {port}...")
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, log_level="info")
