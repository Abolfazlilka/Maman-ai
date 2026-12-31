# Matching a program is only a hint. A lecture can be on YouTube too.
APPS = {
    "telegram.exe": "تلگرام",
    "discord.exe": "دیسکورد",
    "whatsapp.exe": "واتساپ",
    "steam.exe": "استیم",
}
BROWSERS = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe"}
SITES = ("YouTube", "Instagram", "Telegram", "Discord", "TikTok")


def suspect(program, title):
    name = program.casefold()
    if name in BROWSERS:
        return next(
            (site for site in SITES if site.casefold() in title.casefold()), None
        )
    return APPS.get(name)
