"""Пересчёт на раскрытых примерах UD 2.19. См. источники в README.md."""
import json
from pathlib import Path
import sys
from unicodedata import normalize

ROOT = Path(__file__).resolve().parent


def match(a, b):
    return normalize("NFC", a) == normalize("NFC", b)


def review(iso, part):
    wins, losses = [], []
    seen = set()
    before = after = 0
    for sid, token, form, pos, feats, gold, a, b in part["tokens"]:
        if (sid, token) in seen:
            raise ValueError(f"Повтор {sid}#{token}")
        seen.add((sid, token))
        x, y = match(a, gold), match(b, gold)
        before += x
        after += y
        if x == y:
            continue
        target = wins if y else losses
        target.append(f"**{form}** · {pos} · {feats}\n\n{part['context'][sid]}\n\n"
                      f"Было «{a}», стало «{b}». В корпусе «{gold}». {sid}#{token}\n")
    n = len(seen)
    assert after - before == len(wins) - len(losses)
    title = (f"{iso} · {before}/{n} → {after}/{n} · "
             f"исправлений {len(wins)}, ухудшений {len(losses)}")
    page = (f"# {title}\n\n## Исправления\n\n" + "\n".join(wins)
            + "\n## Ухудшения\n\n" + "\n".join(losses))
    dest = ROOT / "review"
    dest.mkdir(exist_ok=True)
    (dest / f"{iso}.md").write_text(page, encoding="utf-8")
    print(title)


if __name__ == "__main__":
    data = json.loads((ROOT / "exercise.json").read_bytes())
    chosen = sys.argv[1:] or list(data)
    for code in chosen:
        if code not in data:
            raise SystemExit("Выберите rus, hye или quc")
        review(code, data[code])
