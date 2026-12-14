import os
import sys

_LIB = os.path.join(os.path.dirname(__file__), "..", "..", "plugins", "astelier", "lib")
sys.path.insert(0, os.path.abspath(_LIB))
_BEHAVIOR = os.path.join(os.path.dirname(__file__), "..", "behavior")
sys.path.insert(0, os.path.abspath(_BEHAVIOR))
