"""Generate README examples from synthetic data using Pillow and Qt offscreen."""

import os
import tempfile
from datetime import date, timedelta
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PIL import Image
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

from maman.app import Companion, ROOT
from maman.core.coach import Window
from maman.ui.studio import Studio


def preview():
    app = QApplication([])
    QFontDatabase.addApplicationFont(str(ROOT / "assets/Vazirmatn.ttf"))
    output = ROOT / "docs/images"
    with tempfile.TemporaryDirectory() as folder:
        pet = Companion(lambda: Window(), Path(folder))
        pet.timer.stop()
        pet.tray.hide()
        for i in range(60, -1, -1):
            day = (date.today() - timedelta(days=i)).isoformat()
            pet.records.append(
                dict(
                    day=day,
                    start=day + "T10:00:00",
                    focus=(53 * i + 37) % 76 * 60,
                    away=120,
                    unknown=60,
                )
            )
        pet.prefs.update(
            theme="dark", tasks=[["مدار منطقی", 25, False], ["مرور فصل اول", 15, True]]
        )
        pet.apply_settings()
        panel = pet.panel
        panel.resize(936, 750)
        panel.show()
        dialog = Studio(pet)
        dialog.resize(780, 690)
        frames = []
        for index in (0, 1, 2):
            panel.switch(index)
            app.processEvents()
            image = panel.grab().toImage()
            frames.append(Image.fromqimage(image).convert("RGB"))
        frames[0].save(output / "dashboard.png")
        frames[0].save(
            output / "walkthrough.gif",
            save_all=True,
            append_images=frames[1:],
            duration=2300,
            loop=0,
        )
        dialog.tabs.setCurrentIndex(1)
        dialog.buttons.button(1).setFocus()
        dialog.show()
        app.processEvents()
        dialog.grab().save(str(output / "progress.png"))
        dialog.close()
        panel.close()


if __name__ == "__main__":
    preview()
