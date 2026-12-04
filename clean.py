"""Turn raw email bodies into clean text. Pure functions, no network."""
import re
from bs4 import BeautifulSoup

ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None)
REPLY_MARKERS = [
    re.compile(r"^\s*On .{5,200}wrote:\s*$", re.I | re.M),
    re.compile(r"^\s*-{2,}\s*Original Message\s*-{2,}", re.I | re.M),
    re.compile(r"^\s*From:\s.+\n\s*Sent:\s", re.I | re.M),
]


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "head", "img"]):
        tag.decompose()
    # drop visually hidden text (a common injection trick)
    for tag in soup.find_all(style=re.compile(r"display\s*:\s*none|font-size\s*:\s*0|color\s*:\s*#?fff(fff)?\b", re.I)):
        tag.decompose()
    return soup.get_text("\n")


def clean_body(body: str) -> str:
    text = html_to_text(body) if re.search(r"<(html|div|p|br|table)\b", body, re.I) else body
    text = text.translate(ZERO_WIDTH)
    for pat in REPLY_MARKERS:  # cut quoted history
        m = pat.search(text)
        if m:
            text = text[: m.start()]
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(">"))
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
