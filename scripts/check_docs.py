"""Check repository-relative Markdown links and section anchors offline."""

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def anchors(path):
    document = path.read_text(encoding="utf-8")
    names = set(re.findall(r'<a (?:id|name)="([^"]+)"', document))
    for heading in re.findall(r"^#{1,6} (.+)$", document, re.MULTILINE):
        names.add(re.sub(r"[^\w -]", "", heading.lower()).strip().replace(" ", "-"))
    return names


def main():
    documents = list(ROOT.glob("*.md")) + list(ROOT.glob("[!.]*/**/*.md"))
    checked = 0
    failures = []
    for doc in documents:
        for link in re.findall(r"\]\(([^)\s]+)\)", doc.read_text(encoding="utf-8")):
            parts = urlsplit(link)
            if parts.scheme or parts.netloc:
                continue
            target = (doc.parent / unquote(parts.path)).resolve() if parts.path else doc
            if ROOT not in target.parents or not target.is_file() or (
                parts.fragment and unquote(parts.fragment) not in anchors(target)
            ):
                failures.append(f"{doc.relative_to(ROOT)} -> {link}")
            checked += 1
    if failures:
        raise SystemExit("\n".join(failures))
    print(f"Checked {checked} local links in {len(documents)} Markdown files.")


if __name__ == "__main__":
    main()
