import sys
import os
from krita import Krita

# Add venv site-packages to sys.path
# We assume the venv is located at the project root where the plugin is being developed.
# For production, users might need to configure this path.
VENV_PATH = "/home/ogame0522/Programs/Python/krita-plugins/krasync/venv/lib/python3.12/site-packages"

if os.path.exists(VENV_PATH) and VENV_PATH not in sys.path:
    sys.path.append(VENV_PATH)

from .krasync import KraSyncExtension

# Register the extension
Krita.instance().addExtension(KraSyncExtension(Krita.instance()))
