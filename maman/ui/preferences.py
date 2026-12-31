import sys
import threading
from datetime import date

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QShortcut
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox

from maman.core.progress import read_json, settings, stats, write_json
from maman.platform.desktop import latest, startup

from .dashboard import STYLE
from .language import EN, localize, theme
from .studio import Studio


class Preferences:
    can_autostart = sys.platform == "win32"

    @property
    def en(self):
        return self.prefs["language"] == "en"

    def tr_text(self, text):
        return EN.get(text, text) if self.en else text

    def load_preferences(self):
        self.config = self.folder / "settings.json"
        self.first_run = not self.config.exists()
        try:
            self.prefs = settings(read_json(self.config))
        except (OSError, ValueError, RecursionError):
            self.prefs = settings({})
        self.break_until = 0
        self.reminders = {"eyes": 0, "water": 0}
        self.checking = False

    def persist(self):
        try:
            write_json(self.config, self.prefs)
        except OSError:
            QMessageBox.warning(
                self.panel,
                "Maman",
                "Could not save settings." if self.en else "تنظیمات ذخیره نشد.",
            )

    def initialize(self):
        self.update_result.connect(self.show_update)
        for combo, fn in [
            ("Ctrl+Return", self.run_pause),
            ("Ctrl+P", self.studio),
            ("Ctrl+1", lambda: self.panel.switch(0)),
            ("Ctrl+2", lambda: self.panel.switch(1)),
            ("Ctrl+3", lambda: self.panel.switch(2)),
        ]:
            QShortcut(combo, self.panel, activated=fn)
        QApplication.styleHints().colorSchemeChanged.connect(self.appearance)
        self.apply_settings()
        if self.prefs["updates"]:
            self.check_update(True)

    def appearance(self, *args):
        p = self.prefs
        dark = p["theme"] == "dark" or (
            p["theme"] == "system"
            and QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        )
        self.panel.setStyleSheet(
            theme(STYLE, p, dark).replace(
                "Vazirmatn", self.chosen or self.default_family
            )
        )
        self.panel.chart.dark = dark
        for label in self.panel.findChildren(QLabel):
            css = label.property("sourceStyle") or label.styleSheet()
            if "font-size:" in css and not any(
                c in css for c in ("#fffdf6", "#9ce5bd", "#d1e8db")
            ):
                label.setProperty("sourceStyle", css)
                label.setStyleSheet(css + "color:#e6f4ef;" if dark else css)
        self.panel.chart.update()

    def apply_settings(self):
        p = self.prefs
        panel = self.panel
        if self.width() != p["size"]:
            self.set_size(p["size"])
        self.setWindowOpacity(p["opacity"] / 100)
        if p["quiet"]:
            self.bubble.hide()
        self.appearance()
        localize(panel, self.en)
        localize(self.palette, self.en)
        panel.setWindowTitle(
            "Maman • Study companion" if self.en else "مامان  •  همراه مطالعه"
        )
        panel.chart.english = self.en
        panel.dial.english = self.en
        panel.goal.setPlaceholderText(
            "e.g. Logic circuits or UI design"
            if self.en
            else "مثلاً مدار منطقی یا طراحی رابط کاربری"
        )
        panel.fonts.setItemText(
            0, ("Automatic" if self.en else "خودکار") + " • " + self.default_family
        )
        for i in range(panel.duration.count()):
            panel.duration.setItemText(
                i, str(panel.duration.itemData(i)) + (" min" if self.en else " دقیقه")
            )
        panel.ai_note.setText(
            "Optional: sends your goal and browser tab titles to local Ollama (qwen2.5:3b)."
            if self.en
            else "اختیاری • هدف و عنوان تب‌های مرورگر برای تحلیل به مدل qwen2.5:3b در Ollama روی دستگاه فرستاده می‌شود."
        )
        panel.ai_status.setText(
            self.tr_text(
                "منتظر تب مرورگر"
                if panel.ai.isChecked()
                else "تشخیص با قواعد داخلی فعاله."
            )
        )
        for action, caption in zip(
            self.menu.actions(),
            ["Dashboard", "Break / Resume", "Quit"]
            if self.en
            else ["داشبورد مامان", "استراحت یا ادامه", "خروج"],
        ):
            action.setText(caption)
        self.tray.setToolTip("Maman" if self.en else "مامان")
        if self.summary()["level"] <= p["outfit"]:
            p["outfit"] = 0
        self.render_pose()
        panel.report()
        panel.refresh()

    def summary(self):
        return stats(self.records, date.today(), self.prefs["daily"])

    def studio(self):
        dialog = Studio(self)
        accepted = dialog.exec()
        selected = getattr(dialog, "selected", None)
        dialog.deleteLater()
        if not accepted:
            return
        self.prefs = dialog.p
        if self.session and not self.prefs["analytics"]:
            self.session.prefs["analytics"] = False
            self.session.apps.clear()
        self.apply_settings()
        self.persist()
        if selected and not self.session:
            self.break_until = 0
            self.panel.switch(0)
            self.panel.quickstart(*selected[:2])

    def autostart(self, enable=None):
        try:
            return startup(self.root, enable)
        except OSError:
            QMessageBox.warning(
                self.panel,
                "Maman",
                "Windows startup unavailable."
                if self.en
                else "دسترسی به تنظیمات شروع ویندوز ممکن نیست.",
            )
            return False

    def check_update(self, automatic=False):
        if self.checking:
            return
        self.checking = True

        def run():
            try:
                result = latest()
            except (OSError, ValueError, KeyError, TypeError):
                result = None
            self.update_result.emit(result, automatic)

        threading.Thread(target=run, daemon=True).start()

    def show_update(self, result, automatic):
        self.checking = False
        if result:
            if (
                QMessageBox.question(
                    self.panel,
                    "Maman",
                    result
                    + (" • Open on GitHub?" if self.en else " • باز کردن در گیت‌هاب؟"),
                )
                == QMessageBox.Yes
            ):
                QDesktopServices.openUrl(
                    QUrl("https://github.com/Abolfazlilka/Maman-ai/releases/latest")
                )
        elif not automatic:
            text = (
                ("Could not check releases." if self.en else "بررسی نسخه ممکن نشد.")
                if result is None
                else ("Up to date." if self.en else "به‌روز است.")
            )
            QMessageBox.information(self.panel, "Maman", text)
