from datetime import date, timedelta
from math import ceil

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from maman.core.history import focus_summary

from .language import EN
from .studio import calendar_day

INK = "#133e36"
MINT = "#9ce5bd"
PAPER = "#fffdf6"
NAMES = {"focus": "مرتبط", "away": "مشکوک", "unknown": "نامشخص", "idle": "بدون تعامل"}
DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
STYLE = """
QWidget {color:#153e37; font-family:'Vazirmatn'; font-size:15px;}
#canvas,QScrollArea {background:#f4f3ea;border:none;}
#hero {background:#153f37; border-radius:24px;}
#card {background:#fffdf6; border-radius:19px; border:1px solid #dedfd3;}
#note {background:#fbe6c5; border-radius:15px;}
#soft {background:#e2eee3; border-radius:15px;}
QLabel {background:transparent;}
QPushButton, QLineEdit, QComboBox {border:none; background:#e9ede4; padding:7px 14px; border-radius:12px; min-height:27px;}
QLineEdit, QComboBox {border:1px solid #d5dacd; background:#fffef9;}
QLineEdit:focus {border:1px solid #368667;}
QPushButton {font-weight:600;}
QPushButton:hover {background:#c9e6d3;}
QPushButton:checked, #primary {color:white; background:#175646;}
#primary:hover {background:#24755e;}
#mint {background:#9ce5bd;}
#mint:hover {background:#c0f8d7;}
#peach {background:#ffc69b;}
#peach:hover {background:#ffb37c;}
QComboBox::drop-down {border:0px; width:19px;}
QPushButton:disabled {background:#e9ece5;color:#829489;}
QCheckBox {spacing:10px;}
QCheckBox::indicator {width:23px;height:23px;}
QToolTip {color:#153e37;background:#fffdf6;}
"""


def fa(value):
    return str(value).translate(DIGITS)


def clock(seconds):
    m, s = divmod(max(0, ceil(seconds)), 60)
    return fa(f"{m:02}:{s:02}")


def label(text="", size=15, color=INK, bold=False):
    item = QLabel(text)
    item.setTextFormat(Qt.PlainText)
    item.setStyleSheet(
        f"font-size:{size}px; color:{color};font-weight:{700 if bold else 400};"
    )
    return item


def btn(text, action, style=""):
    b = QPushButton(text, objectName=style)
    b.clicked.connect(lambda: action())
    b.setCursor(Qt.PointingHandCursor)
    return b


def block(name="card", horizontal=False, pad=16):
    item = QFrame(objectName=name)
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(item)
    layout.setContentsMargins(pad, pad, pad, pad)
    layout.setSpacing(10)
    return item, layout


class Dial(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(162, 162)
        self.value = 0
        self.text = clock(1500)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for color, span in [("#396359", 360), (MINT, max(2, 360 * self.value))]:
            pen = QPen(QColor(color), 9)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.drawArc(QRectF(8, 8, 146, 146), 1440, -int(16 * span))
        p.setPen(QColor(PAPER))
        font = QFont(self.font().family())
        font.setPixelSize(34)
        font.setBold(True)
        p.setFont(font)
        p.drawText(0, 41, 162, 55, Qt.AlignCenter, self.text)
        font.setPixelSize(13)
        p.setFont(font)
        p.setPen(QColor(MINT))
        p.drawText(
            0,
            93,
            162,
            26,
            Qt.AlignCenter,
            "remaining" if getattr(self, "english", False) else "باقی‌مانده",
        )
        p.end()


class Week(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(142)
        self.data = [0] * 7

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        step = self.width() / 7
        for i, value in enumerate(self.data):
            day = date.today() - timedelta(days=i)
            x = int(step * (i + 0.5))
            h = max(4, int((self.height() - 63) * value / max(60, max(self.data))))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#1c6552" if i == 0 else "#9cd2b1"))
            p.drawRoundedRect(
                QRectF(x - 16, self.height() - 32 - h, 32, h),
                min(h / 2, 8),
                min(h / 2, 8),
            )
            p.setPen(QColor("#edf7f3" if getattr(self, "dark", False) else INK))
            p.drawText(
                x - 30, self.height() - 60 - h, 60, 24, Qt.AlignCenter, fa(value // 60)
            )
            p.drawText(
                x - 36,
                self.height() - 27,
                72,
                25,
                Qt.AlignCenter,
                (
                    ("Today" if not i else day.strftime("%a"))
                    if getattr(self, "english", False)
                    else "امروز"
                    if not i
                    else ["دو", "سه", "چهار", "پنج", "جمعه", "شنبه", "یک"][
                        day.weekday()
                    ]
                ),
            )
        p.end()


class Dashboard(QWidget):
    def __init__(self, pet):
        super().__init__()
        self.pet = pet
        self.setWindowTitle("مامان  •  همراه مطالعه")
        self.setWindowIcon(QIcon(pet.frames[0]))
        self.setLayoutDirection(Qt.RightToLeft)
        self.setStyleSheet(STYLE)
        self.resize(820, min(688, self.screen().availableGeometry().height() - 60))
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        root.addWidget(scroll)
        canvas = QWidget(objectName="canvas")
        canvas.setMinimumWidth(755)
        scroll.setWidget(canvas)
        layout = QVBoxLayout(canvas)
        layout.setContentsMargins(24, 16, 24, 20)
        layout.setSpacing(14)
        top = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(pet.frames[0].scaledToHeight(50, Qt.SmoothTransformation))
        top.addWidget(logo)
        top.addWidget(label("مامان", 26, INK, True))
        top.addSpacing(15)
        self.pages = QStackedWidget()
        self.tabs = []
        for i, name in enumerate(["تمرکز", "گزارش من", "تنظیمات"]):
            tab = btn(name, lambda n=i: self.switch(n))
            tab.setCheckable(True)
            top.addWidget(tab)
            self.tabs.append(tab)
        top.addStretch()
        top.addWidget(btn("برنامه‌ریز", pet.studio, "primary"))
        top.addWidget(btn("فقط شخصیت", self.hide))
        layout.addLayout(top)
        layout.addWidget(self.pages)
        self.home()
        self.history()
        self.settings()
        self.switch(0)
        self.setMinimumWidth(580)

    def page(self):
        page, layout = block("canvas", pad=0)
        layout.setSpacing(14)
        self.pages.addWidget(page)
        return layout

    def home(self):
        layout = self.page()
        hero, row = block("hero", True, 18)
        self.dial = Dial()
        row.addWidget(self.dial)
        row.addSpacing(12)
        text = QVBoxLayout()
        self.badge = label("آمادهٔ شروع", 14, MINT, True)
        self.head = label("امروز چی می‌خونیم؟", 23, PAPER, True)
        self.sub = label("هدفت رو بنویس، من حواسم به زمان هست.", 14, "#d1e8db")
        self.sub.setWordWrap(True)
        for w in [self.badge, self.head, self.sub]:
            text.addWidget(w)
        action = QHBoxLayout()
        self.start = btn("شروع تمرکز", self.pet.run_pause, "mint")
        self.stop = btn("پایان", self.pet.finish, "peach")
        action.addWidget(self.start)
        action.addWidget(self.stop)
        action.addStretch()
        text.addLayout(action)
        row.addLayout(text, 1)
        self.art = QLabel()
        self.art.setFixedSize(160, 168)
        self.art.setAlignment(Qt.AlignCenter)
        row.addWidget(self.art)
        layout.addWidget(hero)
        form, row = block("card", True, 13)
        row.addWidget(label("هدف جلسه", 15, INK, True))
        self.goal = QLineEdit()
        self.goal.setPlaceholderText("مثلاً مدار منطقی یا طراحی رابط کاربری")
        self.goal.setMaxLength(90)
        self.goal.returnPressed.connect(self.pet.run_pause)
        row.addWidget(self.goal, 1)
        self.duration = QComboBox()
        for m in (5, 15, 25, 45, 50, 60, 90):
            self.duration.addItem(fa(m) + " دقیقه", m)
        self.duration.setCurrentIndex(2)
        self.duration.currentIndexChanged.connect(lambda: self.refresh())
        row.addWidget(self.duration)
        layout.addWidget(form)
        info, row = block("soft", True, 14)
        desc = QVBoxLayout()
        self.current = label("", 16, INK, True)
        self.why = label("", 13, "#3d665b")
        desc.addWidget(self.current)
        desc.addWidget(self.why)
        row.addLayout(desc, 1)
        self.yes = btn("درسیه", lambda: self.pet.mark("focus"), "primary")
        self.no = btn("حواس‌پرتیه", lambda: self.pet.mark("away"), "peach")
        row.addWidget(self.yes)
        row.addWidget(self.no)
        layout.addWidget(info)
        stats = QHBoxLayout()
        self.amounts = {}
        for key, color in [
            ("focus", "#177359"),
            ("away", "#b24b33"),
            ("unknown", "#627369"),
        ]:
            card, col = block(pad=12)
            col.setSpacing(1)
            col.addWidget(label(NAMES[key], 14, color))
            self.amounts[key] = label(clock(0), 25, color, True)
            col.addWidget(self.amounts[key])
            stats.addWidget(card)
        layout.addLayout(stats)
        quick, items = block("note", True, 10)
        items.addWidget(label("شروع سریع", 14, INK, True))
        for title, goal, mins in [
            ("کدنویسی", "C++ برنامه نویسی", 45),
            ("مرور درس", "مرور مدار منطقی", 25),
            ("مطالعهٔ آزاد", "مطالعه آزاد", 15),
        ]:
            items.addWidget(btn(title, lambda g=goal, m=mins: self.quickstart(g, m)))
        items.addStretch()
        self.quick = quick
        layout.addWidget(quick)
        layout.addStretch()

    def quickstart(self, goal, minutes):
        self.pet.break_until = 0
        if self.pet.en:
            goal = {
                "C++ برنامه نویسی": "C++ programming",
                "مرور مدار منطقی": "Logic circuits",
                "مطالعه آزاد": "Reading",
            }.get(goal, goal)
        if self.duration.findData(minutes) < 0:
            self.duration.addItem(
                f"{minutes} min" if self.pet.en else fa(minutes) + " دقیقه", minutes
            )
        self.goal.setText(goal)
        self.duration.setCurrentIndex(self.duration.findData(minutes))
        self.pet.run_pause()

    def history(self):
        layout = self.page()
        card, col = block()
        col.addWidget(label("هفت روز گذشته  ·  دقیقه‌های مرتبط", 18, INK, True))
        self.chart = Week()
        col.addWidget(self.chart)
        self.summary = label()
        self.summary.setWordWrap(True)
        col.addWidget(self.summary)
        layout.addWidget(card)
        card, col = block()
        col.addWidget(label("آخرین جلسه‌ها", 18, INK, True))
        self.rows = [label() for _ in range(4)]
        for row in self.rows:
            col.addWidget(row)
        layout.addWidget(card)
        self.advice = label("", 15, INK, True)
        self.advice.setWordWrap(True)
        layout.addWidget(self.advice)
        layout.addStretch()

    def settings(self):
        layout = self.page()
        card, col = block()
        col.addWidget(label("همراه دسکتاپ", 18, INK, True))
        sizes = QHBoxLayout()
        for title, n in [("کوچک", 130), ("متوسط", 200), ("بزرگ", 290)]:
            sizes.addWidget(btn(title, lambda s=n: self.pet.set_size(s)))
        col.addLayout(sizes)
        fonts = QHBoxLayout()
        fonts.addWidget(label("فونت فارسی", 15, INK, True))
        self.fonts = QComboBox()
        self.fonts.setMaxVisibleItems(8)
        self.fonts.addItem("خودکار • " + self.pet.default_family, "")
        for family in self.pet.families:
            self.fonts.addItem(family, family)
        self.fonts.setCurrentIndex(max(0, self.fonts.findData(self.pet.chosen)))
        self.fonts.currentIndexChanged.connect(
            lambda: self.pet.set_family(self.fonts.currentData())
        )
        fonts.addWidget(self.fonts, 1)
        fonts.addWidget(label("یک فنجان چای  ۱۲۳", 17, INK, True))
        col.addLayout(fonts)
        col.addWidget(
            label(
                "برای جابه‌جایی مامان رو بکش. برای دیدن هشت حالت، روش راست‌کلیک کن.", 14
            )
        )
        layout.addWidget(card)
        card, col = block()
        col.addWidget(label("تشخیص روی همین دستگاه", 18, INK, True))
        self.ai = QCheckBox("کمک گرفتن از مدل محلی Ollama")
        self.ai.toggled.connect(self.pet.ai_changed)
        col.addWidget(self.ai)
        self.ai_note = note = label(
            "",
            14,
        )
        note.setWordWrap(True)
        col.addWidget(note)
        self.ai_status = label("تشخیص با قواعد داخلی فعاله.", 14, "#287553")
        col.addWidget(self.ai_status)
        layout.addWidget(card)
        layout.addWidget(
            label(
                "وقتی جلسه‌ای فعال نیست، مامان فقط روی دسکتاپ می‌مونه و پنجره‌ها رو بررسی نمی‌کنه.",
                14,
            )
        )
        bottom = QHBoxLayout()
        bottom.addWidget(btn("پاک کردن گزارش‌ها", self.pet.clear_history))
        bottom.addStretch()
        bottom.addWidget(btn("خروج از مامان", self.pet.shutdown, "peach"))
        layout.addLayout(bottom)
        layout.addStretch()

    def switch(self, index):
        self.pages.setCurrentIndex(index)
        for i, tab in enumerate(self.tabs):
            tab.setChecked(i == index)
        if index == 1:
            self.report()

    def report(self):
        records = self.pet.records
        en = self.pet.en
        week, streak = focus_summary(records, date.today())
        self.chart.data = week
        self.summary.setText(
            f"7 days: {clock(sum(week))} • Streak: {streak} • Best day: {clock(max(week))}"
            if en
            else fa(
                f"تمرکز هفت روز: {clock(sum(week))}   •   "
                f"روزهای متوالی تا امروز: {streak}   •   بهترین روز: {clock(max(week))}"
            )
        )
        self.chart.update()
        for i, row in enumerate(self.rows):
            if i >= len(records):
                row.setText(
                    (
                        "Finish a session to see your report."
                        if en
                        else "بعد از پایان اولین جلسه، گزارشت اینجا میاد."
                    )
                    if i == 0
                    else ""
                )
                continue
            r = records[-1 - i]
            row.setText(
                fa(
                    calendar_day(date.fromisoformat(r["day"]), self.pet.prefs["jalali"])
                    + "  "
                    + r["start"][11:16]
                )
                + "     •     "
                + "      ".join(
                    (EN[NAMES[k]] if en else NAMES[k]) + " " + clock(r[k])
                    for k in ("focus", "away", "unknown")
                )
            )
        self.advice.setText(self.pet.tr_text(self.pet.recommend()))

    def refresh(self):
        p = self.pet
        s = p.session
        active = bool(s and not p.paused)
        self.quick.setVisible(not s)
        self.goal.setEnabled(not s)
        self.duration.setEnabled(not s)
        self.stop.setVisible(bool(s))
        self.start.setText(("مکث" if active else "ادامه") if s else "شروع تمرکز")
        self.badge.setText(
            ("در حال تمرکز" if active else "وقت استراحت") if s else "آمادهٔ شروع"
        )
        self.head.setText(
            self.head.fontMetrics().elidedText(s.goal, Qt.ElideRight, 295)
            if s
            else "امروز چی می‌خونیم؟"
        )
        self.sub.setText(p.tip)
        self.dial.value = s.elapsed / s.target if s else 0
        self.dial.text = clock(
            s.target - s.elapsed if s else self.duration.currentData() * 60
        )
        self.dial.update()
        if self.art.property("frame") != int(p.mood):
            self.art.setProperty("frame", int(p.mood))
            self.art.setPixmap(
                p.frames[p.mood].scaled(
                    160, 166, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )
        can_mark = bool(
            active and p.window.app and s.state != "idle" and s.last_key == p.window.key
        )
        for b in (self.yes, self.no):
            b.setEnabled(can_mark)
        self.current.setText(
            (NAMES[s.state] + "  ·  " + (p.window.app[:24] or "—"))
            if active
            else "بررسی پنجره‌ها متوقفه"
        )
        self.why.setText(
            self.why.fontMetrics().elidedText(s.explanation, Qt.ElideRight, 390)
            if active
            else "فقط هنگام جلسه، برنامهٔ فعال بررسی می‌شه."
        )
        for k, item in self.amounts.items():
            item.setText(clock(s.totals[k] if s else 0))
        if p.en:
            self.start.setText(
                ("Pause" if active else "Resume") if s else "Start focus"
            )
            self.badge.setText(("Focusing" if active else "Paused") if s else "Ready")
            if not s:
                self.head.setText("What will we study?")
            self.sub.setText(p.tr_text(p.tip))
            self.current.setText(
                EN[NAMES[s.state]] + " · " + (p.window.app[:24] or "—")
                if active
                else "Window checks paused"
            )
            self.why.setText(
                "Checking relevance to your goal"
                if active
                else "Only active sessions inspect windows."
            )
        if p.break_until:
            import time

            self.dial.text = clock(p.break_until - time.monotonic())
            self.badge.setText("Break" if p.en else "استراحت")
            self.start.setText("End break" if p.en else "پایان استراحت")
