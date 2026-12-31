from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractButton, QLabel

EN = {
    "مامان": "Maman",
    "تمرکز": "Focus",
    "گزارش من": "History",
    "تنظیمات": "Settings",
    "فقط شخصیت": "Hide",
    "برنامه‌ریز": "Planner",
    "پایان": "Finish",
    "هدف جلسه": "Goal",
    "درسیه": "Relevant",
    "حواس‌پرتیه": "Distracting",
    "مرتبط": "Focus",
    "مشکوک": "Suspicious",
    "نامشخص": "Unknown",
    "بدون تعامل": "Idle",
    "شروع سریع": "Presets",
    "کدنویسی": "Coding",
    "مرور درس": "Review",
    "مطالعهٔ آزاد": "Reading",
    "هفت روز گذشته  ·  دقیقه‌های مرتبط": "Last seven days · focus minutes",
    "آخرین جلسه‌ها": "Recent sessions",
    "همراه دسکتاپ": "Desktop companion",
    "کوچک": "Small",
    "متوسط": "Medium",
    "بزرگ": "Large",
    "فونت فارسی": "Font",
    "یک فنجان چای  ۱۲۳": "A cup of tea 123",
    "برای جابه‌جایی مامان رو بکش. برای دیدن هشت حالت، روش راست‌کلیک کن.": "Drag to move. Right-click for all eight expressions.",
    "تشخیص روی همین دستگاه": "On-device classification",
    "کمک گرفتن از مدل محلی Ollama": "Use local Ollama model",
    "وقتی جلسه‌ای فعال نیست، مامان فقط روی دسکتاپ می‌مونه و پنجره‌ها رو بررسی نمی‌کنه.": "Window checks run only during active sessions.",
    "پاک کردن گزارش‌ها": "Clear history",
    "خروج از مامان": "Quit",
    "اندازه": "Size",
    "داشبورد": "Dashboard",
    "خروج": "Quit",
    "چای": "Tea",
    "بافتنی": "Knitting",
    "دست‌به‌کمر": "Stern",
    "دمپایی": "Slipper",
    "استراحت": "Break",
    "آفرین": "Proud",
    "خواب‌آلود": "Sleepy",
    "تشخیص با قواعد داخلی فعاله.": "Using built-in rules.",
    "منتظر تب مرورگر": "Waiting for browser tab",
    "مدل در دسترس نیست؛ فعلاً از قواعد داخلی استفاده می‌کنم.": "Model unavailable. Using rules.",
    "مدل محلی فعاله.": "Local model active.",
    "تشخیص قطعی نبود.": "No clear answer.",
    "در حال بررسی تب…": "Checking tab…",
    "باشه عزیزم، یادم می‌مونه تا آخر این جلسه.": "Got it for this session.",
    "اینم برای درسه؟ از داشبورد بهم بگو.": "Is this relevant? Tell me in the dashboard.",
    "گزارش ذخیره نشد، فضای دیسک رو بررسی کن.": "Could not save history. Check disk space.",
    "حذف گزارش‌ها ممکن نشد.": "Could not delete history.",
    "فونت فقط برای همین اجرا تغییر کرد.": "Font changed for this run only.",
    "هدفت رو بنویس، من حواسم به زمان هست.": "Set your goal. I’ll watch the clock.",
    "دفعهٔ بعد با دکمهٔ «درسیه» پنجره‌های مرتبط رو بهم معرفی کن.": "Mark useful windows as relevant next time.",
    "این بار یه هدف کوچیک‌تر بذاریم و ۱۵ دقیقه امتحانش کنیم؟": "Try a smaller goal for 15 minutes.",
    "خسته نباشی! یه لیوان آب بخور، بعد بریم سراغ هدف بعدی.": "Nice work. Drink some water before the next goal.",
    "اول بنویس قراره روی چی تمرکز کنی.": "Enter a goal first.",
    "هر وقت آماده بودی ادامه بده.": "Resume when ready.",
    "برو سراغ کارت، از همین‌جا می‌تونی تشخیصم رو اصلاح کنی.": "Get started. Correct my suggestions here.",
    "زمان‌سنج تا برگشتت متوقفه.": "Timer paused until you return.",
    "اگه برای درسه، بهم بگو تا یاد بگیرم.": "Mark this as relevant if it helps.",
    "نمی‌دونم این پنجره به هدفت مربوطه یا نه.": "Is this window relevant?",
    "خوبه، همین‌طور ادامه بده.": "Good work. Keep going.",
}


def localize(widget, en):
    widget.setLayoutDirection(Qt.LeftToRight if en else Qt.RightToLeft)
    for kind in (QLabel, QAbstractButton):
        for child in widget.findChildren(kind):
            key = child.property("sourceFa")
            if not key and child.text() in EN:
                key = child.text()
                child.setProperty("sourceFa", key)
            if key:
                child.setText(EN[key] if en else key)


def theme(css, prefs, dark):
    accent = {"mint": "#175646", "blue": "#205885", "plum": "#733b65"}[prefs["accent"]]
    css = css.replace("#175646", accent).replace("#153f37", accent)
    css += """
        QListWidget,QSpinBox {background:#e9ede4;padding:6px;border-radius:8px;}
        QPushButton#section {padding:7px 4px; min-height:28px; border:2px solid transparent;}
        QPushButton#section:hover {background:#c9e6d3;}
        QPushButton#section:checked {background:ACCENT; color:white; border-color:#63bd9b;}
        QPushButton#section:focus {border-color:#60aeec;}
        QProgressBar {background:#d4e4dc; color:#0c3026; border:0; border-radius:6px; min-height:26px;}
        QProgressBar::chunk {background:#77cea6;border-radius:6px;}
        QScrollBar:vertical {background:transparent; width:10px;}
        QScrollBar::handle:vertical {background:#83a499; min-height:30px; border-radius:5px;}
        QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
        QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:transparent;}
    """.replace("ACCENT", accent)
    if dark:
        for old, new in {
            "#153e37": "#edf7f3",
            "#f4f3ea": "#121b21",
            "#fffdf6": "#202d36",
            "#fbe6c5": "#3c3436",
            "#e2eee3": "#293d40",
            "#e9ede4": "#354753",
            "#fffef9": "#18222c",
            "#c9e6d3": "#396154",
            "#dedfd3": "#3c5055",
            "#d5dacd": "#516568",
        }.items():
            css = css.replace(old, new)
        css += "#mint,#peach {color:#16392e;} QComboBox QAbstractItemView {background:#202d36;}"
    return css
