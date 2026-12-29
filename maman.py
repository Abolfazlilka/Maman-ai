import sys
import time
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QPixmap, QPainter, QRegion, QBitmap
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QGridLayout, QVBoxLayout, QHBoxLayout
)
from moods import Mood, Reactions

NAMES = ["چای", "بافتنی", "مشکوک", "دست‌به‌کمر", "دمپایی", "استراحت", "آفرین", "خواب‌آلود"]
LINES = [
    "چای آوردم، شروع کنیم؟", "من یه رج می‌بافم، تو هم یه صفحه بخون.",
    "مامان جان، درسیه؟", "هنوز همون‌جایی؟", "دمپایی رو دیدی یا نزدیک‌تر بیام؟",
    "بیا یه کم میوه بخور.", "آفرین، برگشتی!", "دیر وقته عزیزم، نمی‌خوابی؟"
]
ROOT = Path(__file__).resolve().parent
CENTER = Qt.AlignCenter


def sprites():
    sheet = QPixmap(str(ROOT / "assets" / "maman.png"))
    if sheet.isNull():
        raise FileNotFoundError("assets/maman.png")
    # Leave the narrow gap between the two rows out of both frames.
    return [sheet.copy(round(i % 4 * sheet.width() / 4), 446 if i >= 4 else 0,
                       443, 441 if i >= 4 else 439) for i in range(8)]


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
            QLabel, QPushButton {font: 14px 'Tahoma'; color:#214940;}
            #title {font:bold 23px 'Tahoma';}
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
            icon.setPixmap(pet.frames[mood].scaled(68, 68, Qt.KeepAspectRatio, Qt.SmoothTransformation))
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
        quit_button = button("خروج", QApplication.quit)
        quit_button.setObjectName("quit")
        actions.addWidget(quit_button)
        body.addLayout(actions)

    def open_for(self, pet):
        self.rest.setText("ادامهٔ بررسی" if pet.paused else "استراحت و توقف بررسی")
        self.status.setText("بررسی متوقف شده" if pet.paused else
                            "برنامهٔ فعال  ·  " + (pet.program or "نامشخص")[:34])
        for i, tile in enumerate(self.tiles):
            tile.setProperty("active", i == pet.mood)
            tile.style().unpolish(tile)
            tile.style().polish(tile)
        self.adjustSize()
        area = pet.screen().availableGeometry()
        left = pet.x() - self.width() - 6
        if left < area.left():
            left = pet.x() + pet.width() + 6
        self.move(bounded(area, self.size(), QPoint(left, pet.y() + pet.height() - self.height())))
        self.show()


def bounded(area, size, pos):
    return QPoint(max(area.left(), min(pos.x(), area.right() - size.width() + 1)),
                  max(area.top(), min(pos.y(), area.bottom() - size.height() + 1)))


class Maman(QWidget):
    def __init__(self, read_window):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                         Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.frames = sprites()
        self.read_window = read_window
        self.program = self.reason = ""
        self.started = time.monotonic()
        self.reactions = Reactions()
        self.drag = None
        self.paused = False
        self.preview_until = 0
        self.mood = Mood.TEA
        self.palette = Palette(self)
        self.bubble = QWidget(None, Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                            Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus)
        self.bubble.setAttribute(Qt.WA_TranslucentBackground)
        self.bubble.setAttribute(Qt.WA_ShowWithoutActivating)
        self.line = QLabel()
        self.line.setAlignment(CENTER)
        layout = QVBoxLayout(self.bubble)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.line)
        self.line.setTextFormat(Qt.PlainText)
        self.line.setStyleSheet("background:#fff9e9; color:#20483e; border:2px solid #29554a;"
                                  "border-radius:17px; padding:10px 15px; font: bold 14px 'Tahoma';")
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
        self.image = self.frames[self.mood].scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        # Exclude transparent pixels from mouse hits so desktop icons stay usable.
        alpha = self.image.toImage().createAlphaMask(Qt.ThresholdDither)
        self.setMask(QRegion(QBitmap.fromImage(alpha)))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.image)
        painter.end()

    def set_size(self, size):
        self.palette.hide()
        self.bubble.hide()
        point = self.pos() + QPoint((self.width() - size) // 2, self.height() - size)
        area = self.screen().availableGeometry()
        self.resize(size, size)
        self.move(bounded(area, self.size(), point))
        self.render_pose()

    def say(self, line):
        self.line.setText(line)
        self.bubble.adjustSize()
        pos = self.pos() + QPoint((self.width() - self.bubble.width()) // 2, -self.bubble.height() - 8)
        area = self.screen().availableGeometry()
        if pos.y() < area.top():
            pos.setY(self.y() + self.height() + 6)
        self.bubble.move(bounded(area, self.bubble.size(), pos))
        self.bubble.show()
        self.dismiss.start(4500)

    def pose(self, mood):
        self.mood = mood
        self.render_pose()
        self.say(LINES[mood])

    def preview(self, mood):
        self.palette.hide()
        self.preview_until = time.monotonic() + 7
        self.pose(mood)

    def toggle_break(self):
        self.palette.hide()
        self.paused = not self.paused
        self.preview_until = 0
        self.reactions = Reactions()
        self.started = time.monotonic()
        self.program = self.reason = ""
        self.pose(Mood.BREAK if self.paused else Mood.TEA)

    def tick(self):
        if self.palette.isVisible() or self.drag is not None:
            return
        now = time.monotonic()
        if now < self.preview_until:
            return
        if self.paused:
            if self.mood != Mood.BREAK:
                self.pose(Mood.BREAK)
            return
        self.program, self.reason = self.read_window()
        mood = self.reactions.observe(self.reason, now - self.started, time.localtime().tm_hour)
        if mood != self.mood:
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
            self.move(bounded(screen.availableGeometry(), self.size(), self.origin + point - self.drag))

    def mouseReleaseEvent(self, event):
        if self.drag is not None:
            if (event.globalPosition().toPoint() - self.drag).manhattanLength() < 5:
                self.say(LINES[self.mood] if self.paused or not self.program else
                         (self.reason or self.program) + "  ·  " + LINES[self.mood])
            self.drag = None
            self.setCursor(Qt.OpenHandCursor)


if __name__ == "__main__":
    from windows import foreground
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pet = Maman(foreground)
    pet.show()
    QTimer.singleShot(200, lambda: pet.say(LINES[0]))
    sys.exit(app.exec())
