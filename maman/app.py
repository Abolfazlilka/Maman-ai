import json
import sys
import threading
import time
from pathlib import Path
from queue import SimpleQueue

from PySide6.QtCore import (
    QLockFile,
    QPoint,
    QPropertyAnimation,
    QStandardPaths,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QBitmap, QFontDatabase, QIcon, QPainter, QPixmap, QRegion
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from maman.core.coach import Sprint, Window, ask_local
from maman.core.history import load_records
from maman.core.moods import Mood, Reactions
from maman.core.suspicion import BROWSERS
from maman.ui.dashboard import Dashboard
from maman.ui.poses import blink, sulk
from maman.ui.preferences import Preferences
from maman.ui.typography import installed, preferred

NAMES = ["چای", "بافتنی", "مشکوک", "دست‌به‌کمر", "دمپایی", "استراحت", "آفرین", "خواب‌آلود"]
LINES = [
    "چای آوردم، شروع کنیم؟",
    "من یه رج می‌بافم، تو هم یه صفحه بخون.",
    "مامان جان، درسیه؟",
    "هنوز همون‌جایی؟",
    "دمپایی رو دیدی یا نزدیک‌تر بیام؟",
    "بیا یه کم میوه بخور.",
    "آفرین، برگشتی!",
    "دیر وقته عزیزم، نمی‌خوابی؟",
]
ROOT = Path(__file__).resolve().parents[1]
CENTER = Qt.AlignCenter


def sprites():
    sheet = QPixmap(str(ROOT / "assets" / "maman.png"))
    if sheet.isNull():
        raise FileNotFoundError("assets/maman.png")
    # Leave the narrow gap between the two rows out of both frames.
    return [
        sheet.copy(
            round(i % 4 * sheet.width() / 4),
            446 if i >= 4 else 0,
            443,
            441 if i >= 4 else 439,
        )
        for i in range(8)
    ]


def button(text, callback):
    item = QPushButton(text)
    item.setCursor(Qt.PointingHandCursor)
    item.clicked.connect(lambda: callback())
    return item


class Palette(QWidget):
    def __init__(self, pet):
        super().__init__(None, Qt.Popup | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setLayoutDirection(Qt.RightToLeft)
        shell = QVBoxLayout(self)
        shell.setContentsMargins(0, 0, 0, 0)
        card = QWidget(objectName="card")
        shell.addWidget(card)
        card.setStyleSheet("""
            #card {background:#fffaf0; border:2px solid #264841; border-radius:24px;}
            QLabel, QPushButton {font: 14px 'Vazirmatn'; color:#214940;}
            #title {font:bold 23px 'Vazirmatn';}
            #status {color:#75513c; font-size:13px;}
            QPushButton {border:none; border-radius:12px; background:#f3ecde; padding:9px;}
            QPushButton:hover {background:#ffd993;}
            QPushButton[active="true"] {background:#bce6cf;}
            #rest {background:#23594d; color:white;}
            #rest:hover {background:#357865;}
            #quit {color:#9e3f32; background:#f9e3d8;}
        """)
        body = QVBoxLayout(card)
        body.setContentsMargins(18, 18, 18, 18)
        body.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(QLabel("مامان", objectName="title"))
        top.addStretch()
        top.addWidget(button("  ×  ", self.hide))
        body.addLayout(top)
        self.status = QLabel(objectName="status")
        self.status.setTextFormat(Qt.PlainText)
        body.addWidget(self.status)
        grid = QGridLayout()
        grid.setSpacing(6)
        body.addLayout(grid)
        self.tiles = []
        for mood in Mood:
            tile = button("", lambda m=mood: pet.preview(m))
            tile.setFixedSize(89, 106)
            layout = QVBoxLayout(tile)
            layout.setContentsMargins(2, 4, 2, 5)
            icon = QLabel()
            icon.setPixmap(
                pet.frames[mood].scaled(
                    68, 68, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )
            layout.addWidget(icon, alignment=CENTER)
            layout.addWidget(QLabel(NAMES[mood]), alignment=CENTER)
            tile.setAccessibleName(NAMES[mood])
            grid.addWidget(tile, mood // 4, mood % 4)
            self.tiles.append(tile)
        sizes = QHBoxLayout()
        sizes.addWidget(QLabel("اندازه"))
        for label, size in [("کوچک", 130), ("متوسط", 200), ("بزرگ", 290)]:
            sizes.addWidget(button(label, lambda s=size: pet.set_size(s)))
        body.addLayout(sizes)
        actions = QHBoxLayout()
        self.rest = button("", pet.toggle_break)
        self.rest.setObjectName("rest")
        actions.addWidget(self.rest, 1)
        actions.addWidget(button("داشبورد", pet.open_panel))
        quit_button = button("خروج", pet.shutdown)
        quit_button.setObjectName("quit")
        actions.addWidget(quit_button)
        body.addLayout(actions)

    def open_for(self, pet):
        self.rest.setText(
            ("ادامه" if pet.paused else "استراحت") if pet.session else "شروع جلسه"
        )
        self.status.setText(
            "بررسی متوقف شده"
            if pet.paused or not pet.session
            else "برنامهٔ فعال  ·  " + (pet.program or "نامشخص")[:34]
        )
        if pet.en:
            self.rest.setText(
                ("Resume" if pet.paused else "Break")
                if pet.session
                else "Start session"
            )
            self.status.setText(
                "Checks paused"
                if pet.paused or not pet.session
                else "Active • " + pet.program[:34]
            )
        for i, tile in enumerate(self.tiles):
            tile.setProperty("active", i == pet.mood)
            tile.style().unpolish(tile)
            tile.style().polish(tile)
        self.adjustSize()
        area = pet.screen().availableGeometry()
        left = pet.x() - self.width() - 6
        if left < area.left():
            left = pet.x() + pet.width() + 6
        self.move(
            bounded(
                area, self.size(), QPoint(left, pet.y() + pet.height() - self.height())
            )
        )
        self.show()


def bounded(area, size, pos):
    return QPoint(
        max(area.left(), min(pos.x(), area.right() - size.width() + 1)),
        max(area.top(), min(pos.y(), area.bottom() - size.height() + 1)),
    )


class Maman(QWidget):
    def __init__(self, read_window):
        super().__init__(
            None,
            Qt.Tool
            | Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.frames = sprites()
        self.closed = {
            m: blink(self.frames[m], m == Mood.KNIT) for m in (Mood.KNIT, Mood.TEA)
        }
        self.back = sulk(self.frames[Mood.STERN])
        self.turned = False
        self.blinking = False
        self.next_blink = 0
        self.blink_timer = QTimer(self, singleShot=True)
        self.blink_timer.timeout.connect(self.open_eyes)
        self.read_window = read_window
        self.program = self.reason = ""
        self.started = time.monotonic()
        self.reactions = Reactions()
        self.drag = None
        self.paused = False
        self.preview_until = 0
        self.mood = Mood.TEA
        self.palette = Palette(self)
        self.bubble = QWidget(
            None,
            Qt.ToolTip
            | Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.WindowTransparentForInput
            | Qt.WindowDoesNotAcceptFocus,
        )
        self.bubble.setAttribute(Qt.WA_TranslucentBackground)
        self.bubble.setAttribute(Qt.WA_ShowWithoutActivating)
        self.line = QLabel()
        self.line.setAlignment(CENTER)
        layout = QVBoxLayout(self.bubble)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.line)
        self.line.setTextFormat(Qt.PlainText)
        self.line.setStyleSheet(
            "background:#fff9e9; color:#20483e; border:2px solid #29554a;"
            "border-radius:17px; padding:10px 15px; font: bold 14px 'Vazirmatn';"
        )
        self.dismiss = QTimer(self, singleShot=True)
        self.dismiss.timeout.connect(self.bubble.hide)
        self.resize(200, 200)
        area = self.screen().availableGeometry()
        self.move(area.right() - 223, area.bottom() - 215)
        self.render_pose()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)
        self.setCursor(Qt.OpenHandCursor)

    def render_pose(self):
        source = self.frames[self.mood]
        if self.turned and self.mood == Mood.STERN:
            source = self.back
        elif self.blinking:
            source = self.closed.get(self.mood, source)
        self.image = source.scaled(
            self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        prefs = getattr(self, "prefs", {})
        if prefs.get("outfit"):
            from PySide6.QtGui import QColor

            painter = QPainter(self.image)
            painter.setCompositionMode(QPainter.CompositionMode_SourceAtop)
            painter.fillRect(
                0,
                int(self.height() * 0.57),
                self.width(),
                self.height(),
                QColor("#773175bc" if prefs["outfit"] == 1 else "#779637c5"),
            )
            painter.end()
        # Exclude transparent pixels from mouse hits so desktop icons stay usable.
        alpha = self.image.toImage().createAlphaMask(Qt.ThresholdDither)
        self.setMask(QRegion(QBitmap.fromImage(alpha)))
        self.update()

    def open_eyes(self):
        self.blinking = False
        self.render_pose()

    def paintEvent(self, event):
        painter = QPainter(self)
        y = getattr(self, "breath", 0)
        painter.drawPixmap(0, y, self.width(), self.height() - y, self.image)
        painter.end()

    def set_size(self, size):
        self.palette.hide()
        self.bubble.hide()
        point = self.pos() + QPoint((self.width() - size) // 2, self.height() - size)
        area = self.screen().availableGeometry()
        self.resize(size, size)
        self.move(bounded(area, self.size(), point))
        self.render_pose()
        if hasattr(self, "prefs") and self.prefs["size"] != size:
            self.prefs["size"] = size
            self.persist()

    def say(self, line):
        if self.prefs["quiet"]:
            return
        line = self.tr_text(line)
        if self.prefs["name"].strip():
            line = self.prefs["name"].strip() + (", " if self.en else "، ") + line
        self.line.setText(line)
        self.bubble.adjustSize()
        pos = self.pos() + QPoint(
            (self.width() - self.bubble.width()) // 2, -self.bubble.height() - 8
        )
        area = self.screen().availableGeometry()
        if pos.y() < area.top():
            pos.setY(self.y() + self.height() + 6)
        self.bubble.move(bounded(area, self.bubble.size(), pos))
        self.bubble.show()
        self.dismiss.start(4500)

    def pose(self, mood):
        self.mood = mood
        self.render_pose()
        if self.prefs["animated"]:
            self.fade.stop()
            self.fade.setStartValue(self.prefs["opacity"] / 200)
            self.fade.setEndValue(self.prefs["opacity"] / 100)
            self.fade.start()
        if not self.prefs["exam"] or mood in (
            Mood.LOOK,
            Mood.STERN,
            Mood.SLIPPER,
            Mood.PROUD,
        ):
            self.say(self.dialogue(mood))

    def dialogue(self, mood):
        if mood in (Mood.LOOK, Mood.STERN, Mood.SLIPPER):
            style = self.prefs["personality"]
            if style != "kind":
                pairs = {
                    "strict": ("همین الان برگرد سر درس.", "Back to work now."),
                    "fun": ("این تب جزو امتحانه؟", "Is this tab on the exam?"),
                    "calm": (
                        "این پنجره شاید به هدفت مرتبط نباشه.",
                        "This window may be unrelated.",
                    ),
                    "buddy": (
                        "رفیق، برگردیم به برنامه؟",
                        "Hey buddy, back to the plan?",
                    ),
                }
                return pairs[style][self.en]
        return (
            [
                "Tea? Let's begin.",
                "One row for me, one page for you.",
                "Is this for class?",
                "Still there?",
                "Do you see the slipper?",
                "Have some fruit.",
                "Welcome back!",
                "Time for a rest.",
            ][mood]
            if self.en
            else LINES[mood]
        )

    def preview(self, mood):
        self.palette.hide()
        self.preview_until = time.monotonic() + 7
        self.pose(mood)

    def mousePressEvent(self, event):
        self.bubble.hide()
        if event.button() == Qt.RightButton:
            self.palette.open_for(self)
        elif event.button() == Qt.LeftButton:
            self.drag = event.globalPosition().toPoint()
            self.origin = self.pos()
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self.drag is not None:
            point = event.globalPosition().toPoint()
            screen = QApplication.screenAt(point) or self.screen()
            self.move(
                bounded(
                    screen.availableGeometry(),
                    self.size(),
                    self.origin + point - self.drag,
                )
            )

    def mouseReleaseEvent(self, event):
        if self.drag is not None:
            if (event.globalPosition().toPoint() - self.drag).manhattanLength() < 5:
                self.say(self.dialogue(self.mood))
            self.drag = None
            self.setCursor(Qt.OpenHandCursor)


class Companion(Maman, Preferences):
    update_result = Signal(object, bool)
    root = ROOT

    def __init__(self, read_window, folder):
        super().__init__(read_window)
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        self.load_preferences()
        self.fade = QPropertyAnimation(self, b"windowOpacity", self)
        self.fade.setDuration(260)
        self.file = folder / "sessions.json"
        self.records = load_records(self.file)
        self.session = None
        self.window = Window()
        self.results = SimpleQueue()
        self.busy = False
        self.attempted = set()
        self.asked = set()
        self.generation = 0
        self.retry = 0
        self.tip = self.recommend()
        self.families = installed()
        self.default_family = preferred(self.families)
        self.chosen = ""
        self.card = self.palette.findChild(QWidget, "card")
        self.card_style = self.card.styleSheet()
        self.line_style = self.line.styleSheet()
        self.pref = folder / "font.txt"
        try:
            saved = self.pref.read_text("utf8")
            self.chosen = saved if saved in self.families else ""
        except (OSError, ValueError):
            pass
        self.panel = Dashboard(self)
        self.set_family(self.chosen, False)
        self.panel.refresh()
        self.tray = QSystemTrayIcon(QIcon(self.frames[0]), self)
        self.menu = QMenu()
        self.menu.addAction("داشبورد مامان", self.open_panel)
        self.menu.addAction("استراحت یا ادامه", self.toggle_break)
        self.menu.addAction("خروج", self.shutdown)
        self.tray.setContextMenu(self.menu)
        self.tray.setToolTip("مامان")
        self.tray.activated.connect(
            lambda why: self.open_panel() if why == QSystemTrayIcon.Trigger else None
        )
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.initialize()

    def set_family(self, choice, save=True):
        self.chosen = choice
        name = choice or self.default_family
        self.appearance()
        self.card.setStyleSheet(self.card_style.replace("Vazirmatn", name))
        self.line.setStyleSheet(self.line_style.replace("Vazirmatn", name))
        if save:
            try:
                self.pref.write_text(choice, "utf8")
            except OSError:
                self.say("فونت فقط برای همین اجرا تغییر کرد.")
        self.panel.refresh()

    def open_panel(self):
        self.palette.hide()
        self.panel.refresh()
        self.panel.showNormal()
        self.panel.raise_()
        self.panel.activateWindow()

    def recommend(self):
        if not self.records:
            return "هدفت رو بنویس، من حواسم به زمان هست."
        last = self.records[-1]
        if last["unknown"] > last["focus"]:
            return "دفعهٔ بعد با دکمهٔ «درسیه» پنجره‌های مرتبط رو بهم معرفی کن."
        if last["away"] > last["focus"] / 3:
            return "این بار یه هدف کوچیک‌تر بذاریم و ۱۵ دقیقه امتحانش کنیم؟"
        return "خسته نباشی! یه لیوان آب بخور، بعد بریم سراغ هدف بعدی."

    def save(self):
        try:
            temp = self.file.with_suffix(".tmp")
            temp.write_text(json.dumps(self.records[-500:]), "utf8")
            temp.replace(self.file)
        except OSError:
            self.say("گزارش ذخیره نشد، فضای دیسک رو بررسی کن.")

    def clear_history(self):
        if (
            QMessageBox.question(
                self.panel,
                "Maman",
                "Delete all session reports?"
                if self.en
                else "همهٔ گزارش‌های ذخیره‌شده پاک بشن؟",
            )
            == QMessageBox.Yes
        ):
            try:
                self.file.unlink(missing_ok=True)
            except OSError:
                self.say("حذف گزارش‌ها ممکن نشد.")
                return
            self.records.clear()
            self.prefs["outfit"] = 0
            self.render_pose()
            self.persist()
            self.tip = self.recommend()
            self.panel.report()
            self.panel.refresh()

    def shutdown(self):
        self.persist()
        if self.session:
            self.finish(False)
        self.tray.hide()
        QApplication.quit()

    def run_pause(self):
        if self.break_until:
            self.break_until = 0
            self.tip = self.recommend()
            self.panel.refresh()
            return
        if not self.session:
            goal = self.panel.goal.text().strip()
            if not goal:
                self.panel.goal.setFocus()
                self.tip = "اول بنویس قراره روی چی تمرکز کنی."
                self.panel.refresh()
                return
            from copy import deepcopy

            self.session = Sprint(
                goal, self.panel.duration.currentData(), deepcopy(self.prefs)
            )
            self.started = time.monotonic()
            self.paused = False
            self.asked.clear()
            self.attempted.clear()
        else:
            self.paused = not self.paused
            self.session.last = None
            self.session.last_key = None
            self.session.pending = self.session.unsure = 0
            self.session.alert_time = 0
        self.reactions = Reactions()
        self.preview_until = 0
        self.pose(Mood.BREAK if self.paused else Mood.TEA)
        self.tip = (
            "هر وقت آماده بودی ادامه بده."
            if self.paused
            else "برو سراغ کارت، از همین‌جا می‌تونی تشخیصم رو اصلاح کنی."
        )
        self.panel.refresh()

    def toggle_break(self):
        self.palette.hide()
        if self.session:
            self.run_pause()
        else:
            self.panel.switch(0)
            self.open_panel()

    def finish(self, show=True):
        if not self.session:
            return
        record = self.session.report()
        complete = self.session.elapsed >= self.session.target
        before = self.summary()
        self.session = None
        self.generation += 1
        self.window = Window()
        self.paused = False
        self.program = self.reason = ""
        self.preview_until = 0
        self.pose(Mood.PROUD)
        self.started = time.monotonic()
        if sum(record[k] for k in ("focus", "away", "unknown")):
            self.records.append(record)
            del self.records[:-500]
            self.save()
            after = self.summary()
            if before["today"] < self.prefs["daily"] * 60 <= after["today"]:
                self.say(
                    "★ Daily goal reached!"
                    if self.en
                    else "★ آفرین! به هدف امروز رسیدی!"
                )
            elif before["week"] < self.prefs["daily"] * 420 <= after["week"]:
                self.say(
                    "★ Weekly mission complete!"
                    if self.en
                    else "★ مأموریت هفتگی کامل شد!"
                )
            elif after["level"] > before["level"]:
                self.say(
                    f"★ Level {after['level']}"
                    if self.en
                    else f"★ سطح {after['level']}"
                )
        if show and complete and self.prefs["pomodoro"]:
            self.break_until = time.monotonic() + self.prefs["rest"] * 60
            self.mood = Mood.BREAK
            self.render_pose()
        self.tip = self.recommend()
        self.panel.refresh()
        self.panel.report()
        if show and not self.prefs["quiet"]:
            self.panel.switch(0 if self.break_until else 1)
            self.open_panel()

    def mark(self, choice):
        if (
            self.session
            and not self.paused
            and self.window.key == self.session.last_key
        ):
            self.session.correct(self.window, choice)
            app = self.window.key[0]
            if (
                app
                and self.prefs["remember"]
                and app not in BROWSERS
                and len(app) <= 260
            ):
                memory = self.prefs["learned"]
                if app not in memory and len(memory) >= 500:
                    memory.pop(next(iter(memory)))
                memory[app] = choice
                self.persist()
                self.panel.refresh()
                self.say("App remembered." if self.en else "این برنامه یادم می‌مونه.")
                return
            self.panel.refresh()
            self.say("باشه عزیزم، یادم می‌مونه تا آخر این جلسه.")

    def ai_changed(self, enabled):
        self.generation += 1
        self.attempted.clear()
        self.retry = 0
        if self.session:
            self.session.answers.clear()
        self.panel.ai_status.setText(
            self.tr_text(
                "منتظر تب مرورگر" if enabled else "تشخیص با قواعد داخلی فعاله."
            )
        )

    def model(self, now):
        if not self.results.empty():
            gen, key, result = self.results.get()
            self.busy = False
            if gen == self.generation and self.session:
                if result == "error":
                    self.panel.ai_status.setText(
                        self.tr_text(
                            "مدل در دسترس نیست؛ فعلاً از قواعد داخلی استفاده می‌کنم."
                        )
                    )
                    self.retry = now + 60
                else:
                    if result:
                        self.session.answers[key] = result
                        if key == self.session.last_key:
                            self.session.pending = 0
                    self.panel.ai_status.setText(
                        self.tr_text(
                            "مدل محلی فعاله." if result else "تشخیص قطعی نبود."
                        )
                    )
        w = self.window
        if (
            not self.panel.ai.isChecked()
            or self.busy
            or now < self.retry
            or w.key in self.attempted
            or w.app.lower() not in BROWSERS
            or self.session.pending < 4
            or self.session.state == "focus"
            or w.key in self.session.rules
        ):
            return
        self.attempted.add(w.key)
        self.busy = True
        self.panel.ai_status.setText(self.tr_text("در حال بررسی تب…"))
        gen, goal = self.generation, self.session.goal

        def worker():
            try:
                reply = ask_local(goal, w)
            except (OSError, ValueError, TypeError, KeyError):
                reply = "error"
            self.results.put((gen, w.key, reply))

        threading.Thread(target=worker, daemon=True).start()

    def tick(self):
        now = time.monotonic()
        s = self.session
        if self.prefs["animated"] and self.isVisible():
            self.breath = (0, 1, 2, 1)[int(now) % 4]
            if now >= self.next_blink and self.mood in self.closed:
                self.next_blink = now + 6
                self.blinking = True
                self.render_pose()
                self.blink_timer.start(135)
            self.update()
        if self.break_until and now >= self.break_until:
            self.break_until = 0
            self.panel.refresh()
            self.say("Break over. Ready?" if self.en else "استراحت تموم شد، آماده‌ای؟")
        if self.drag is not None or self.palette.isVisible():
            if s:
                s.last = None
            return
        if not s or self.paused:
            if now >= self.preview_until:
                mood = Mood.BREAK if self.paused or self.break_until else Mood.KNIT
                if sys.platform == "win32" and not self.break_until:
                    from maman.platform.windows import idle_seconds

                    if idle_seconds() >= 180:
                        mood = Mood.SLEEP
                if (
                    self.mood != mood
                    and now - self.started > 6
                    and not self.bubble.isVisible()
                ):
                    self.mood = mood
                    self.render_pose()
            if self.panel.isVisible() and self.break_until:
                self.panel.refresh()
            return
        w = self.read_window()
        if w is None:
            s.last = None
            self.panel.refresh()
            return
        self.window = w
        self.program = w.app
        previous = s.elapsed
        s.update(w, now)
        for key, interval, fa, en in [
            ("eyes", 1200, "۲۰ ثانیه به دور نگاه کن.", "Look far away for 20 seconds."),
            ("water", 2700, "یه لیوان آب بخور.", "Drink some water."),
        ]:
            if self.prefs[key] and not self.prefs["exam"]:
                self.reminders[key] += s.elapsed - previous
                if self.reminders[key] >= interval:
                    self.reminders[key] %= interval
                    self.say(en if self.en else fa)
        if s.elapsed >= s.target:
            self.finish()
            return
        if s.state != "idle":
            self.model(now)
        self.reason = s.explanation if s.state == "away" else ""
        mood = self.reactions.observe(
            self.reason, now - self.started, time.localtime().tm_hour
        )
        if s.state == "idle":
            mood = Mood.SLEEP
        if self.prefs["exam"] and s.state == "away":
            mood = Mood.STERN
        turn = mood == Mood.STERN and self.reactions.streak >= 45
        if turn != self.turned:
            self.turned = turn
            self.render_pose()
        if now >= self.preview_until and mood != self.mood:
            if mood in (Mood.LOOK, Mood.STERN, Mood.SLIPPER):
                s.alerts += 1
            if mood == Mood.LOOK and now - getattr(self, "last_look", -100) < 30:
                self.mood = mood
                self.render_pose()
                s.alerts -= 1
            else:
                if mood == Mood.LOOK:
                    self.last_look = now
                self.pose(mood)
        if (
            not self.prefs["exam"]
            and s.unsure >= 15
            and w.app
            and w.key not in self.asked
            and len(self.asked) < 3
        ):
            self.asked.add(w.key)
            self.say("اینم برای درسه؟ از داشبورد بهم بگو.")
        self.tip = {
            "idle": "زمان‌سنج تا برگشتت متوقفه.",
            "away": "اگه برای درسه، بهم بگو تا یاد بگیرم.",
            "unknown": "نمی‌دونم این پنجره به هدفت مربوطه یا نه.",
            "focus": "خوبه، همین‌طور ادامه بده.",
        }[s.state]
        self.panel.refresh()


def launch():
    from maman.platform.windows import foreground

    app = QApplication(sys.argv)
    app.setApplicationName("MamanAI")
    app.setQuitOnLastWindowClosed(False)
    QFontDatabase.addApplicationFont(str(ROOT / "assets" / "Vazirmatn.ttf"))
    if "--smoke-test" in sys.argv:
        from tempfile import TemporaryDirectory
        from maman.ui.studio import Studio

        with TemporaryDirectory() as tmp:
            pet = Companion(lambda: Window(), Path(tmp))
            pet.timer.stop()
            pet.tray.hide()
            pet.panel.grab()
            dialog = Studio(pet)
            dialog.grab()
            dialog.close()
            pet.panel.close()
        return
    exe = Path(sys.executable).parent
    folder = (
        exe / "data"
        if getattr(sys, "frozen", False) and (exe / "portable.flag").exists()
        else Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    )
    folder.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(folder / "session.lock"))
    if not lock.tryLock(0):
        QMessageBox.information(
            None,
            "مامان",
            "مامان در حال اجراست. روی شخصیت راست‌کلیک کن و داشبورد رو بزن.",
        )
        return
    import logging
    from logging.handlers import RotatingFileHandler

    logger = logging.getLogger("maman")
    try:
        logger.addHandler(
            RotatingFileHandler(folder / "errors.log", maxBytes=65536, backupCount=1)
        )
    except OSError:
        logger.addHandler(logging.NullHandler())

    def report_error(kind, error, tb):
        logger.error("%s line %d", kind.__name__, tb.tb_lineno if tb else 0)
        sys.__excepthook__(kind, error, tb)

    sys.excepthook = report_error
    pet = Companion(foreground, folder)
    pet.show()
    pet.open_panel()
    if pet.first_run:
        welcome = QMessageBox(pet.panel)
        welcome.setWindowTitle("Maman AI")
        welcome.setText(
            "خوش اومدی! هدف و مدت رو انتخاب کن. فقط حین جلسه برنامهٔ فعال بررسی می‌شه. برای تنظیمات و کارها، برنامه‌ریز رو باز کن.\n\nWelcome! Choose a goal and duration. Active windows are checked only in a session. Open Planner for tasks and preferences."
        )
        welcome.addButton("فارسی", QMessageBox.AcceptRole)
        english = welcome.addButton("English", QMessageBox.AcceptRole)
        welcome.exec()
        pet.prefs["language"] = "en" if welcome.clickedButton() == english else "fa"
        pet.apply_settings()
        pet.persist()
    app.exec()


if __name__ == "__main__":
    launch()
