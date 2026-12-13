#!/usr/bin/env python3
"""posts/*.md 를 읽어 _site/ 에 정적 페이지와 Atom 피드를 만든다.

글 파일 이름: YYYY-MM-DD-아무거나.md
제목: 본문 첫 번째 '# ' 줄. 없으면 날짜.
"""
import datetime as dt
import html
import re
import shutil
from pathlib import Path
from urllib.parse import quote

import markdown

ROOT = Path(__file__).resolve().parent
POSTS = ROOT / "posts"
OUT = ROOT / "_site"

SITE_TITLE = "handwritten-thoughts"
AUTHOR = "Junseo Go"
AUTHOR_URL = "https://github.com/gary5876"
BASE_URL = "https://gary5876.github.io/handwritten-thoughts/"

NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:-.+)?$")
KST = dt.timezone(dt.timedelta(hours=9))

CSS = """
:root { color-scheme: light dark; --fg: #222; --muted: #888; --bg: #fdfcfa; --line: #e6e2dc; --link: #b4532a; }
@media (prefers-color-scheme: dark) {
  :root { --fg: #e6e3de; --muted: #8a8580; --bg: #1b1a19; --line: #33302d; --link: #e08a5f; }
}
* { box-sizing: border-box; }
body {
  margin: 0 auto; max-width: 40rem; padding: 3rem 1.25rem 4rem;
  background: var(--bg); color: var(--fg);
  font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Pretendard", "Noto Sans KR", sans-serif;
  font-size: 1.0625rem; line-height: 1.85; word-break: keep-all; overflow-wrap: break-word;
}
a { color: var(--link); text-decoration: none; }
a:hover { text-decoration: underline; }
header { margin-bottom: 3rem; }
header a.site { color: var(--fg); font-weight: 600; letter-spacing: -0.01em; }
ul.posts { list-style: none; padding: 0; margin: 0; }
ul.posts li { display: flex; gap: 1.25rem; padding: 0.55rem 0; border-bottom: 1px solid var(--line); }
ul.posts time { color: var(--muted); font-variant-numeric: tabular-nums; flex: none; }
article h1 { font-size: 1.6rem; line-height: 1.4; margin: 0 0 0.4rem; }
article > time { display: block; color: var(--muted); margin-bottom: 2.5rem; }
article img { max-width: 100%; }
blockquote { margin: 1.5rem 0; padding-left: 1rem; border-left: 3px solid var(--line); color: var(--muted); }
pre { overflow-x: auto; padding: 1rem; border: 1px solid var(--line); border-radius: 6px; }
hr { border: 0; border-top: 1px solid var(--line); margin: 2.5rem 0; }
footer { margin-top: 4rem; color: var(--muted); font-size: 0.9rem; }
footer a { color: var(--muted); }
"""

PAGE = """<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="alternate" type="application/atom+xml" title="{site}" href="{root}feed.xml">
<style>{css}</style>
</head>
<body>
<header><a class="site" href="{root}">{site}</a></header>
<main>
{content}
</main>
<footer><a href="{author_url}">{author}</a></footer>
</body>
</html>
"""


class Post:
    def __init__(self, path):
        self.slug = path.stem
        self.date = NAME_RE.match(self.slug).group(1)
        lines = path.read_text(encoding="utf-8").splitlines()
        self.title = self.date
        for i, line in enumerate(lines):
            if line.startswith("# "):
                self.title = line[2:].strip() or self.date
                del lines[i]
                break
        self.body_html = markdown.markdown(
            "\n".join(lines).strip(), extensions=["extra", "sane_lists", "nl2br"]
        )

    @property
    def href(self):
        return quote(self.slug) + "/"


def load_posts():
    posts = []
    for path in POSTS.glob("*.md"):
        if NAME_RE.match(path.stem):
            posts.append(Post(path))
        else:
            print("건너뜀 (파일 이름이 YYYY-MM-DD-... 꼴이 아님):", path.name)
    posts.sort(key=lambda p: p.slug, reverse=True)
    return posts


def page(title, content, root):
    return PAGE.format(
        title=html.escape(title), site=SITE_TITLE, root=root, css=CSS, content=content,
        author=AUTHOR, author_url=AUTHOR_URL,
    )


def index_html(posts):
    if not posts:
        return page(SITE_TITLE, "", "./")
    items = "\n".join(
        '<li><time>{}</time><a href="./{}">{}</a></li>'.format(p.date, p.href, html.escape(p.title))
        for p in posts
    )
    return page(SITE_TITLE, '<ul class="posts">\n' + items + "\n</ul>", "./")


def post_html(p):
    content = "<article>\n<h1>{}</h1>\n<time>{}</time>\n{}\n</article>".format(
        html.escape(p.title), p.date, p.body_html
    )
    return page(p.title + " | " + SITE_TITLE, content, "../")


def feed_xml(posts):
    def stamp(date):
        return date + "T00:00:00+09:00"

    updated = stamp(posts[0].date) if posts else dt.datetime.now(KST).isoformat(timespec="seconds")
    entries = []
    for p in posts:
        url = BASE_URL + p.href
        entries.append(
            "<entry>\n<title>{t}</title>\n<link href=\"{u}\"/>\n<id>{u}</id>\n"
            "<updated>{d}</updated>\n<content type=\"html\">{c}</content>\n</entry>".format(
                t=html.escape(p.title), u=html.escape(url), d=stamp(p.date), c=html.escape(p.body_html)
            )
        )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom">\n'
        "<title>{site}</title>\n<link href=\"{base}\"/>\n<link rel=\"self\" href=\"{base}feed.xml\"/>\n"
        "<id>{base}</id>\n<updated>{upd}</updated>\n<author><name>{author}</name></author>\n"
        "{entries}\n</feed>\n"
    ).format(site=SITE_TITLE, base=BASE_URL, upd=updated, author=AUTHOR, entries="\n".join(entries))


def main():
    posts = load_posts()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "index.html").write_text(index_html(posts), encoding="utf-8")
    (OUT / "feed.xml").write_text(feed_xml(posts), encoding="utf-8")
    for p in posts:
        d = OUT / p.slug
        d.mkdir()
        (d / "index.html").write_text(post_html(p), encoding="utf-8")
    static = ROOT / "static"
    if static.is_dir():
        shutil.copytree(static, OUT, dirs_exist_ok=True)
    images = POSTS / "images"
    if images.is_dir():
        shutil.copytree(images, OUT / "images")
    print("글 {}편 -> {}".format(len(posts), OUT))


if __name__ == "__main__":
    main()
