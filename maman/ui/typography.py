import re

from PySide6.QtGui import QFontDatabase

PREFERRED = (
    "kalameh",
    "کلمه",
    "kalame",
    "peyda",
    "dana",
    "iranyekan",
    "yekanbakh",
    "vazirmatn",
)


def preferred(families):
    def rank(name):
        key = re.sub(r"[\s_-]", "", name.casefold()).replace("ك", "ک")
        for i, base in enumerate(PREFERRED):
            if key.startswith(base):
                return (
                    i,
                    key
                    not in (
                        base,
                        base + "regular",
                        base + "fanum",
                        base + "vf",
                    ),
                    len(key),
                )
        return len(PREFERRED), True, len(key)

    return min(families, key=rank, default="Vazirmatn")


def installed():
    names = QFontDatabase.families(QFontDatabase.WritingSystem.Arabic)
    names = set(names) | {"Vazirmatn"}
    return sorted(
        n
        for n in names
        if not any(ch in n for ch in "'\";{}\\") and not n.startswith("@")
    )
