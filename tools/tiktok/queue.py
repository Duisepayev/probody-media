"""Что опубликовать в TikTok @probody.kz за дату: то же, что в Instagram @probodykz.

python3 tools/tiktok/queue.py 2026-12-28 [2026-12-29 ...]
Печатает JSON: media, caption, dueAt, ai. Картинки ужимает до 1080 px в images/tiktok/.
ai: метка ИИ в TikTok (решение Максата 28.12.2026: в TikTok ставить). Флаг is_ai_generated из reels.json
не используем, он про Instagram. Снятое вживую: "real_footage": true; пост без ИИ-фото: "no_ai": true.
null (мастера): перед публикацией проверить, есть ли среди фото обработанные ИИ; есть, значит метка нужна.
Источники (ветки origin): reels.json, posts.json, masters.json. Перед запуском: git fetch origin.
"""
import io, json, re, subprocess, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REELS = "claude/project-thread-xnbfja"
MASTERS = "claude/project-thread-59omc1"
RAW = "https://raw.githubusercontent.com/Duisepayev/probody-media"


def show(branch, path):
    return subprocess.check_output(["git", "show", f"origin/{branch}:{path}"], cwd=ROOT)


def sha(branch):
    return subprocess.check_output(["git", "rev-parse", f"origin/{branch}"], cwd=ROOT, text=True).strip()


def caption(text):
    # В TikTok нет ссылки в профиле, поэтому убираем отсылку к ней
    text = re.sub(r"\s*[—-]\s*ссылка в шапке профиля", "", text)
    text = text.replace("Download the ProBody app. Link in bio.",
                        "Download the ProBody app: App Store and Google Play.")
    return text.replace("#probodykz", "#probody")


def small(branch, path):
    out = ROOT / "images/tiktok" / Path(path).name
    out.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(io.BytesIO(show(branch, path))).convert("RGB")
    im.thumbnail((1080, 1920), Image.LANCZOS)
    im.save(out, quality=92)
    return str(out.relative_to(ROOT))


def day(date):
    items = []
    for r in json.loads(show(REELS, "reels.json")):
        if r["date"] == date and not r.get("cancelled"):
            items.append({"kind": "reel", "dueAt": f"{date}T13:00:00+05:00", "ai": not r.get("real_footage", False),
                          "video": f"{RAW}/{sha(REELS)}/{r['video']}", "caption": caption(r["caption"])})
    for m in json.loads(show(MASTERS, "masters.json")):
        if m["date"] == date and not m.get("cancelled"):
            items.append({"kind": "masters", "dueAt": f"{date}T17:00:00+05:00", "ai": None,
                          "images": [small(MASTERS, "images/masters/" + i) for i in m["images"]],
                          "caption": caption(m["caption"])})
    for p in json.loads(show("main", "posts.json")):
        if p["date"] == date and not p.get("pending") and not p.get("cancelled"):
            items.append({"kind": "post", "dueAt": f"{date}T19:30:00+05:00", "ai": not p.get("no_ai", False),
                          "images": [small("main", "images/" + p["image"])], "caption": caption(p["caption"])})
    return items


if __name__ == "__main__":
    print(json.dumps({d: day(d) for d in sys.argv[1:]}, ensure_ascii=False, indent=1))
