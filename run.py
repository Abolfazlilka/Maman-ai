import os
import sys
import traceback
from pathlib import Path

if __name__ == "__main__":
    try:
        root = Path(__file__).resolve().parent
        plugins = root / "PySide6" / "plugins"
        if plugins.is_dir():
            os.environ["QT_PLUGIN_PATH"] = str(plugins)
            os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(plugins / "platforms")
        from maman.app import launch

        launch()
    except Exception:
        if "--smoke-test" in sys.argv:
            sys.exit(1)
        if sys.platform != "win32":
            raise
        import ctypes

        ctypes.windll.user32.MessageBoxW(
            None, traceback.format_exc()[-1400:], "Maman AI", 16
        )
        sys.exit(1)
