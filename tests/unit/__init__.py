import os
import sys

_LIB = os.path.join(os.path.dirname(__file__), "..", "..", "plugins", "astelier", "lib")
sys.path.insert(0, os.path.abspath(_LIB))
_BEHAVIOR = os.path.join(os.path.dirname(__file__), "..", "behavior")
sys.path.insert(0, os.path.abspath(_BEHAVIOR))


def fake_app(folder, name, bundle_id=None):
    """A minimal `<name>.app` bundle in `folder`, with an Info.plist naming `bundle_id`."""
    import plistlib
    from pathlib import Path
    bundle = Path(folder) / f"{name}.app"
    (bundle / "Contents").mkdir(parents=True)
    with open(bundle / "Contents" / "Info.plist", "wb") as f:
        plistlib.dump({"CFBundleIdentifier": bundle_id or f"test.{name.replace(' ', '')}"}, f)
    return bundle
