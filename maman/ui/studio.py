"""Planning, achievements, appearance and privacy controls."""

import csv
from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import QCalendar, QDate, Qt
from PySide6.QtGui import QPdfWriter, QTextDocument
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from maman import VERSION
from maman.core.progress import LIMITS, OPTIONS, restore, stats, write_json


def calendar_day(day, jalali):
    if not jalali:
        return day.isoformat()
    parts = QCalendar("Jalali").partsFromDate(QDate(day.year, day.month, day.day))
    return f"{parts.year:04}/{parts.month:02}/{parts.day:02}"


class Studio(QDialog):
    def __init__(self, pet):
        super().__init__(pet.panel)
        self.pet = pet
        from copy import deepcopy

        self.p = deepcopy(pet.prefs)
        self.t = lambda fa, en: en if self.p["language"] == "en" else fa
        t = self.t
        self.setObjectName("canvas")
        self.setLayoutDirection(Qt.LeftToRight if pet.en else Qt.RightToLeft)
        self.setWindowTitle("Maman AI • " + VERSION)
        self.resize(720, 590)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(14)
        self.nav = QHBoxLayout()
        self.nav.setSpacing(8)
        root.addLayout(self.nav)
        self.buttons = QButtonGroup(self)
        self.tabs = QStackedWidget()
        self.buttons.idClicked.connect(self.tabs.setCurrentIndex)
        self.tabs.currentChanged.connect(
            lambda i: self.buttons.button(i).setChecked(True)
        )
        root.addWidget(self.tabs)
        self.today = date.today()
        self.s = stats(pet.records, self.today, self.p["daily"])
        self.plan()
        self.progress()
        self.page(t("ظاهر", "Style"))
        self.field("language", "Language / زبان", ["فارسی", "English"])
        self.field("name", t("اسمت", "Your name"))
        self.field(
            "personality",
            t("شخصیت", "Personality"),
            t(
                ["مهربان", "سخت‌گیر", "شوخ", "منطقی", "رفیق"],
                ["Kind", "Strict", "Funny", "Logical", "Buddy"],
            ),
        )
        self.field(
            "theme",
            t("پوسته", "Theme"),
            t(["سیستم", "روشن", "تیره"], ["System", "Light", "Dark"]),
        )
        self.field(
            "accent",
            t("رنگ", "Accent"),
            t(["نعناعی", "آبی", "آلو"], ["Mint", "Blue", "Plum"]),
        )
        self.field("opacity", t("وضوح شخصیت (%)", "Opacity (%)"))
        self.field("animated", t("حرکت شخصیت", "Animate companion"))
        self.field("jalali", t("تاریخ شمسی", "Persian dates"))
        closet = self.field(
            "outfit",
            t("کمد لباس", "Wardrobe"),
            t(
                ["اصلی", "آبی • سطح ۲", "بنفش • سطح ۳"],
                ["Original", "Blue • level 2", "Purple • level 3"],
            ),
        )
        for i in range(1, 3):
            closet.model().item(i).setEnabled(self.s["level"] > i)
        self.page(t("قوانین", "Rules"))
        self.note(
            t(
                "نام دقیق برنامه یا بخشی از عنوان تب را با ویرگول جدا کن. فهرست حواس‌پرتی اولویت دارد. آدرس واقعی سایت خوانده نمی‌شود.",
                "Comma-separated executable names or tab title keywords. Distractions take priority. URLs are not inspected.",
            )
        )
        self.field("allow", t("مرتبط", "Allowed"))
        self.field("deny", t("حواس‌پرتی", "Distractions"))
        self.field(
            "remember",
            t(
                "یادگیری نام برنامه‌های غیرمرورگر از اصلاح‌ها",
                "Remember corrections for non-browser app names",
            ),
        )
        self.field(
            "analytics",
            t(
                "ثبت نام برنامه و زمان حواس‌پرتی در گزارش",
                "Store distracting app names and times in reports",
            ),
        )
        self.button(
            t("پاک کردن حافظهٔ اصلاح‌ها", "Forget learned rules"),
            lambda: self.p["learned"].clear(),
        )
        self.note(
            t(
                "تغییر قوانین برای جلسهٔ بعد اعمال می‌شود. خاموش کردن آمار، گزارش‌های قبلی را حذف نمی‌کند.",
                "Rules apply to the next session. Disabling statistics keeps previous reports.",
            )
        )
        self.page(t("داده‌ها", "Data"))
        self.note(
            t(
                "نسخهٔ پشتیبان شامل تنظیمات، نام، کارها، قوانین و گزارش‌هاست. فایل رمزگذاری نمی‌شود.",
                "Backups include preferences, name, tasks, rules and history. Files are not encrypted.",
            )
        )
        for name, kind in [
            (t("نسخهٔ پشتیبان", "Backup"), "json"),
            (t("بازیابی", "Restore"), "restore"),
            ("CSV", "csv"),
            ("PDF", "pdf"),
        ]:
            self.button(name, lambda k=kind: self.transfer(k))
        self.page(t("درباره", "About"))
        self.note(
            f"Maman AI   {VERSION}\nAbolfazlilka/Maman-ai\n\n"
            + t(
                "در داشبورد: Ctrl+Enter شروع یا مکث، Ctrl+1 تمرکز، Ctrl+2 گزارش، Ctrl+3 تنظیمات، Ctrl+P برنامه‌ریز.",
                "Dashboard: Ctrl+Enter start/pause, Ctrl+1 focus, Ctrl+2 history, Ctrl+3 settings, Ctrl+P planner.",
            )
        )
        self.field(
            "updates",
            t("بررسی نسخه در GitHub هنگام اجرا", "Check GitHub for updates on launch"),
        )
        self.button(t("بررسی نسخهٔ جدید", "Check for updates"), pet.check_update)
        if pet.can_autostart:
            startup = QCheckBox(
                t("اجرا با ورود به ویندوز", "Launch at Windows sign-in")
            )
            startup.setChecked(pet.autostart())
            was_enabled = startup.isChecked()
            self.accepted.connect(
                lambda: (
                    pet.autostart(startup.isChecked())
                    if startup.isChecked() != was_enabled
                    else None
                )
            )
            self.form.addRow(startup)
        done = QPushButton(t("ذخیره و بستن", "Save and close"), objectName="primary")
        done.setAutoDefault(False)
        self.ensurePolished()
        width = (
            max(
                b.fontMetrics().horizontalAdvance(b.text())
                for b in self.buttons.buttons()
            )
            + 20
        )
        for button in self.buttons.buttons():
            button.setMinimumWidth(max(74, width))
        done.clicked.connect(self.accept)
        root.addWidget(done)

    def page(self, name):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        canvas = QWidget(objectName="card")
        scroll.setWidget(canvas)
        button = QPushButton(name, objectName="section")
        button.setCheckable(True)
        button.setAutoDefault(False)
        button.setCursor(Qt.PointingHandCursor)
        button.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.nav.addWidget(button, 1)
        self.buttons.addButton(button, self.tabs.count())
        self.tabs.addWidget(scroll)
        self.form = QFormLayout(canvas)
        self.form.setContentsMargins(20, 18, 20, 18)
        self.form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.form.setVerticalSpacing(12)

    def note(self, text):
        label = QLabel()
        label.setTextFormat(Qt.PlainText)
        label.setText(text)
        label.setWordWrap(True)
        self.form.addRow(label)

    def button(self, text, callback):
        b = QPushButton(text)
        b.setAutoDefault(False)
        b.clicked.connect(lambda: callback())
        self.form.addRow(b)
        return b

    def field(self, key, title, names=None):
        val = self.p[key]
        if names:
            w = QComboBox()
            w.addItems(names)
            w.setCurrentIndex(OPTIONS[key].index(val))
            w.currentIndexChanged.connect(
                lambda i: self.p.update({key: OPTIONS[key][i]})
            )
        elif type(val) is bool:
            w = QCheckBox(title)
            w.setChecked(val)
            w.toggled.connect(lambda v: self.p.update({key: v}))
            self.form.addRow(w)
            return w
        elif type(val) is int:
            w = QSpinBox()
            w.setRange(*LIMITS[key])
            w.setValue(val)
            w.valueChanged.connect(lambda v: self.p.update({key: v}))
        else:
            w = QLineEdit(val)
            w.setMaxLength(40 if key == "name" else 1024)
            w.textChanged.connect(lambda v: self.p.update({key: v}))
        self.form.addRow(title, w)
        return w

    def plan(self):
        t = self.t
        self.page(t("برنامه", "Plan"))
        row = QHBoxLayout()
        self.subject = QLineEdit()
        self.subject.setMaxLength(90)
        self.subject.setPlaceholderText(t("درس یا کار جدید", "New subject or task"))
        self.minutes = QSpinBox()
        self.minutes.setRange(1, 180)
        self.minutes.setValue(25)
        self.minutes.setSuffix(t(" دقیقه", " min"))
        add = QPushButton(t("افزودن", "Add"))
        add.setAutoDefault(False)
        add.clicked.connect(self.add)
        self.subject.returnPressed.connect(self.add)
        for w in (self.subject, self.minutes, add):
            row.addWidget(w)
        self.form.addRow(row)
        self.tasks = QListWidget()
        self.form.addRow(self.tasks)
        for task in self.p["tasks"]:
            self.insert(task)
        self.tasks.itemChanged.connect(self.toggle)
        self.button(
            t("شروع مورد انتخابی", "Start selected task"), self.start
        ).setEnabled(not self.pet.session)
        self.button(t("حذف مورد انتخابی", "Delete selected task"), self.remove)
        self.field("daily", t("هدف روزانه (دقیقه)", "Daily goal (minutes)"))
        self.field(
            "pomodoro",
            t(
                "استراحت خودکار بعد از پایان زمان",
                "Pomodoro: auto-break when timer ends",
            ),
        )
        self.field("rest", t("استراحت (دقیقه)", "Break (minutes)"))
        self.field("water", t("آب هر ۴۵ دقیقه", "Water every 45 minutes"))
        self.field("eyes", t("استراحت چشم هر ۲۰ دقیقه", "Eye rest every 20 minutes"))
        self.field(
            "quiet",
            t(
                "مزاحم نشو: بدون پیام و باز شدن داشبورد",
                "Do not disturb: suppress bubbles and automatic dashboard",
            ),
        )
        self.field(
            "exam",
            t(
                "امتحان: فقط تذکر حواس‌پرتی و پایان جلسه",
                "Exam: only distraction and completion messages",
            ),
        )

    def insert(self, task):
        title, minutes, done = task
        item = QListWidgetItem(f"{title}   ·   {minutes} min")
        item.setCheckState(Qt.Checked if done else Qt.Unchecked)
        self.tasks.addItem(item)

    def toggle(self, item):
        self.p["tasks"][self.tasks.row(item)][2] = item.checkState() == Qt.Checked

    def add(self):
        name = self.subject.text().strip()
        if name and len(self.p["tasks"]) < 200:
            task = [name, self.minutes.value(), False]
            self.p["tasks"].append(task)
            self.insert(task)
            self.tasks.setCurrentRow(self.tasks.count() - 1)
            self.subject.clear()

    def remove(self):
        i = self.tasks.currentRow()
        if i >= 0:
            self.tasks.takeItem(i)
            self.p["tasks"].pop(i)

    def start(self):
        i = self.tasks.currentRow()
        if i >= 0 and not self.pet.session:
            self.selected = self.p["tasks"][i]
            self.accept()

    def progress(self):
        t = self.t
        self.page(t("کارنامه", "Progress"))
        s = self.s
        self.note(
            f"{calendar_day(self.today, self.p['jalali'])}    •    {s['xp']} XP    •    "
            + t("سطح ", "Level ")
            + str(s["level"])
        )
        for title, value, goal in [
            (t("امروز", "Today"), s["today"], self.p["daily"]),
            (t("۷ روز", "7 days"), s["week"], self.p["daily"] * 7),
            (t("۷ روز قبل", "Prior week"), s["previous"], self.p["daily"] * 7),
            (t("۳۰ روز", "30 days"), s["month"], self.p["daily"] * 30),
        ]:
            bar = QProgressBar()
            bar.setRange(0, goal * 60)
            bar.setValue(min(value, goal * 60))
            bar.setFormat(f"{value // 60} / {goal} " + t("دقیقه", "min"))
            bar.setAlignment(Qt.AlignCenter)
            self.form.addRow(title, bar)
        grade = s["grade"]
        for title, done in [
            (t("مأموریت امروز", "Daily mission"), s["today"] >= self.p["daily"] * 60),
            (
                t("مأموریت هفت روز", "Weekly mission"),
                s["week"] >= 7 * self.p["daily"] * 60,
            ),
        ]:
            self.note(
                ("★ " if done else "☆ ")
                + title
                + " • "
                + (
                    t("تکمیل شد", "Complete")
                    if done
                    else t("در حال انجام", "In progress")
                )
            )
        self.note(
            t("نمرهٔ تمرکز هفته: ", "Weekly focus score: ")
            + (f"{grade}%" if grade is not None else "—")
            + "   •   "
            + t("رکورد جلسه: ", "Best session: ")
            + str(s["best"] // 60)
            + t(" دقیقه", " min")
        )
        if grade is not None:
            self.note(
                t("آفرین! همین ریتم رو ادامه بده.", "Great pace. Keep it up!")
                if grade >= 75
                else t(
                    "این هفته هدف‌های کوچک‌تر امتحان کنیم.",
                    "Try shorter goals this week.",
                )
            )
        if s["peak"] is not None:
            self.note(
                t(
                    "پیشنهاد شروع براساس بیشترین تمرکز: ",
                    "Suggested start based on focus time: ",
                )
                + f"{s['peak']:02}:00"
            )
        if s["apps"]:
            self.note(
                t("حواس‌پرتی هفته: ", "Distractions this week: ")
                + " • ".join(f"{k}: {v}s" for k, v in s["apps"])
            )
        self.note(
            t(
                "۹۱ روز اخیر، امروز پایین سمت راست",
                "Last 91 days, today at bottom right",
            )
        )
        from PySide6.QtWidgets import QGridLayout

        grid = QGridLayout()
        grid.setSpacing(4)
        for i, seconds in enumerate(reversed(s["heat"])):
            cell = QLabel()
            cell.setFixedSize(17, 17)
            color = ["#b6bfba", "#a4e4c2", "#5db48a", "#187255"][
                0 if not seconds else min(3, 1 + seconds // 1200)
            ]
            cell.setStyleSheet(f"background:{color};border-radius:4px")
            cell.setToolTip(
                calendar_day(self.today - timedelta(days=90 - i), self.p["jalali"])
                + f": {seconds // 60} min"
            )
            grid.addWidget(cell, i % 7, 12 - i // 7 if self.isRightToLeft() else i // 7)
        self.form.addRow(grid)
        names = t(
            [
                "بچه مثبت • جلسهٔ کامل",
                "روی دور • ۷ روز متوالی",
                "نابغه • ۱۰۰ ساعت",
                "افتخار خانواده • ۳۰ روز رسیدن به هدف",
                "حواس‌جمع • جلسهٔ کامل با تمرکز صددرصد",
            ],
            [
                "First complete session",
                "7-day streak",
                "100 hours",
                "30 daily goals",
                "Perfect session",
            ],
        )
        for ok, name in zip(s["badges"], names):
            self.note(("★  " if ok else "☆  ") + name)

    def transfer(self, kind):
        t = self.t
        restoring = kind == "restore"
        if restoring and self.pet.session:
            QMessageBox.information(
                self, "Maman", t("اول جلسه رو تمام کن.", "Finish your session first.")
            )
            return
        choose = (
            QFileDialog.getOpenFileName if restoring else QFileDialog.getSaveFileName
        )
        ext = "json" if restoring else kind
        name, _ = choose(
            self,
            "Maman AI",
            "" if restoring else "MamanAI." + ext,
            f"{ext.upper()} (*.{ext})",
        )
        if not name:
            return
        path = Path(name)
        rows = self.pet.records
        try:
            if path.resolve().is_relative_to(self.pet.folder.resolve()):
                raise ValueError("live directory")
            if restoring:
                config, records = restore(path)
                if (
                    QMessageBox.question(
                        self,
                        "Maman",
                        t(
                            "تنظیمات، کارها و گزارش‌ها جایگزین شوند؟",
                            "Replace settings, tasks and history?",
                        ),
                    )
                    != QMessageBox.Yes
                ):
                    return
                for key in ("updates", "analytics", "remember"):
                    config[key] = False
                write_json(self.pet.file, records)
                rows[:] = records
                self.p.update(config)
                self.pet.tip = self.pet.recommend()
                self.accept()
                return
            if kind == "json":
                write_json(path, dict(version=1, settings=self.p, records=rows))
                return
            fields = ("day", "start", "focus", "away", "unknown", "alerts", "target")
            if kind == "csv":
                with path.open("w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.DictWriter(f, fields, extrasaction="ignore")
                    writer.writeheader()
                    writer.writerows(rows)
            else:
                pdf = QPdfWriter(str(path))
                doc = QTextDocument()
                doc.setPlainText(
                    "Maman AI • Session report (seconds)\n"
                    + " | ".join(fields)
                    + "\n"
                    + "\n".join(
                        " | ".join(str(r.get(k, "")) for k in fields) for r in rows
                    )
                )
                doc.print_(pdf)
        except (ValueError, OSError, RecursionError):
            QMessageBox.warning(
                self,
                "Maman",
                t("فایل یا مسیر معتبر نیست.", "Invalid file or location."),
            )
