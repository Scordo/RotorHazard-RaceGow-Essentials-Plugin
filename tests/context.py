import os
import sys

PLUGINS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'custom_plugins')
if PLUGINS_DIR not in sys.path:
    sys.path.insert(0, PLUGINS_DIR)
