#!/usr/bin/env python3
"""Generate YHZ Book Notes and The Wisdom Blueprint pages from DOCX sources."""

from __future__ import annotations

import argparse
import html
import json
import math
import re
from pathlib import Path

from docx import Document
from docx.document import Document as DocumentObject
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl


BOOKS = [
    {
        "no": "01", "file": "Book_Notes_01_Atomic_Habits_YHZ_Insight(2).docx",
        "slug": "atomic-habits", "title": "Atomic Habits", "author": "James Clear",
        "subtitle": "Small habits, big identity, and who our ordinary days are turning us into",
        "question": "Who are your habits turning you into?", "theme": "Identity",
        "theme_class": "theme-identity", "topics": "Self Development · Habits · Growth",
    },
    {
        "no": "02", "file": "Book_Notes_02_The_Purpose_Driven_Life_YHZ_Insight(2).docx",
        "slug": "the-purpose-driven-life", "title": "The Purpose Driven Life", "author": "Rick Warren",
        "subtitle": "It’s not about you. And somehow, that changes everything.",
        "question": "What is your life centered on?", "theme": "Direction",
        "theme_class": "theme-direction", "topics": "Christian Living · Spirituality · Purpose",
    },
    {
        "no": "03", "file": "Book_Notes_03_The_Things_You_Can_See_Only_When_You_Slow_Down_YHZ_Insight(2).docx",
        "slug": "the-things-you-can-see-only-when-you-slow-down", "title": "The Things You Can See Only When You Slow Down", "author": "Haemin Sunim",
        "subtitle": "Maybe life isn’t moving too fast. Maybe we are.",
        "question": "What are you missing because you’re moving too fast?", "theme": "Awareness",
        "theme_class": "theme-awareness", "topics": "Mindfulness · Relationships · Life · Spirituality",
    },
    {
        "no": "04", "file": "Book_Notes_04_The_Subtle_Art_of_Not_Giving_a_Fck_YHZ_Insight(2).docx",
        "slug": "the-subtle-art-of-not-giving-a-fck", "title": "The Subtle Art of Not Giving a F*ck", "author": "Mark Manson",
        "subtitle": "Care deeply. Just not about everything.",
        "question": "What deserves your care?", "theme": "Priorities",
        "theme_class": "theme-priorities", "topics": "Values · Responsibility · Boundaries · Identity · Faith",
    },
    {
        "no": "05", "file": "Book_Notes_05_The_Psychology_of_Money_YHZ_Insight(2).docx",
        "slug": "the-psychology-of-money", "title": "The Psychology of Money", "author": "Morgan Housel",
        "subtitle": "Money, freedom, comparison, and learning what “enough” actually means.",
        "question": "What are we actually trying to buy when we want more?", "theme": "Desire",
        "theme_class": "theme-desire", "topics": "Money · Freedom · Enough · Comparison · Faith",
    },
    {
        "no": "06", "file": "Book_Notes_06_The_Book_You_Wish_Your_Parents_Had_Read_YHZ_Insight (1)(1).docx",
        "slug": "the-book-you-wish-your-parents-had-read", "title": "The Book You Wish Your Parents Had Read", "author": "Philippa Perry",
        "subtitle": "Childhood, patterns, repair, and the home we still get to build.",
        "question": "What parts of your past are still shaping the way you love today?", "theme": "Past Patterns",
        "theme_class": "theme-patterns", "topics": "Childhood · Family · Healing · Relationships · Faith",
    },
    {
        "no": "07", "file": "Book_Notes_07_Master_Your_Emotions_YHZ_Insight(2).docx",
        "slug": "master-your-emotions", "title": "Master Your Emotions", "author": "Brian L. McKenzie",
        "subtitle": "Feeling deeply without letting every feeling decide what happens next.",
        "question": "Are you controlling your emotions, or are they quietly controlling you?", "theme": "Inner Response",
        "theme_class": "theme-response", "topics": "Emotions · Mental Health · Relationships · Growth · Faith",
    },
]


def iter_blocks(parent: DocumentObject):
    for child in parent.element.body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)


def slugify(value: str) -> str:
    value = value.lower().replace("’", "'")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "section"


def inline_html(paragraph: Paragraph) -> str:
    if not paragraph.runs:
        return html.escape(paragraph.text).replace("\n", "<br/>")
    chunks: list[str] = []
    for run in paragraph.runs:
        text = html.escape(run.text).replace("\n", "<br/>")
        if not text:
            continue
        if run.bold:
            text = f"<strong>{text}</strong>"
        if run.italic:
            text = f"<em>{text}</em>"
        chunks.append(text)
    rendered = "".join(chunks)
    return rendered or html.escape(paragraph.text).replace("\n", "<br/>")


def extract_deck(document: DocumentObject) -> str:
    for p in document.paragraphs:
        if p.text.strip() and p.style and p.style.name == "Deck":
            return p.text.strip()
    return ""


def count_words(document: DocumentObject) -> int:
    return sum(len(re.findall(r"\b[\w’'-]+\b", p.text)) for p in document.paragraphs if p.text.strip())


def render_docx_body(document: DocumentObject) -> tuple[str, list[tuple[str, str]]]:
    output: list[str] = []
    toc: list[tuple[str, str]] = []
    seen_ids: dict[str, int] = {}
    started = False
    list_type: str | None = None

    def close_list() -> None:
        nonlocal list_type
        if list_type:
            output.append(f"</{list_type}>")
            list_type = None

    for block in iter_blocks(document):
        if isinstance(block, Paragraph):
            text = block.text.strip()
            if not text:
                continue
            style = block.style.name if block.style else "Normal"
            if not started:
                if style != "Heading 1":
                    continue
                started = True

            if style.startswith("Heading"):
                close_list()
                level_match = re.search(r"(\d+)", style)
                level = int(level_match.group(1)) if level_match else 1
                base_id = slugify(text)
                seen_ids[base_id] = seen_ids.get(base_id, 0) + 1
                section_id = base_id if seen_ids[base_id] == 1 else f"{base_id}-{seen_ids[base_id]}"
                if level == 1:
                    output.append(f'<h2 class="article-h2" id="{section_id}">{inline_html(block)}</h2>')
                    toc.append((section_id, text))
                else:
                    output.append(f'<h3 class="article-h3" id="{section_id}">{inline_html(block)}</h3>')
                continue

            if style in {"List Bullet", "List Number"}:
                wanted = "ul" if style == "List Bullet" else "ol"
                if list_type != wanted:
                    close_list()
                    output.append(f"<{wanted}>")
                    list_type = wanted
                output.append(f"<li>{inline_html(block)}</li>")
                continue

            close_list()
            if style in {"YHZ Quote", "Quote", "Intense Quote"}:
                output.append(f'<p class="article-emphasis"><strong>{inline_html(block)}</strong></p>')
            else:
                output.append(f"<p>{inline_html(block)}</p>")

        elif isinstance(block, Table) and started:
            close_list()
            cell_text: list[str] = []
            for row in block.rows:
                for cell in row.cells:
                    value = " ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())
                    if value and value not in cell_text:
                        cell_text.append(value)
            if cell_text:
                output.append(f'<p class="article-emphasis"><strong>{html.escape(" ".join(cell_text))}</strong></p>')

    close_list()
    return "\n".join(output), toc


def nav(prefix: str, active: str) -> str:
    def cls(item: str) -> str:
        return "nav-link active" if item == active else "nav-link"
    post_active = " active" if active == "posts" else ""
    return f'''<header class="header" id="header">
  <div class="container"><div class="header-content">
    <div class="logo"><p class="site-name"><a href="{prefix}index.html">Yehezkiel's Insight</a></p><p class="tagline">Walking with Faith, Living with Purpose</p></div>
    <nav class="nav" aria-label="Primary navigation"><ul class="nav-list">
      <li><a class="{cls('home')}" href="{prefix}index.html">Home</a></li>
      <li><a class="{cls('about')}" href="{prefix}about.html">About</a></li>
      <li class="nav-item-dropdown"><button class="nav-link nav-dropdown-toggle{post_active}" type="button" aria-expanded="false">Posts <span class="nav-chevron" aria-hidden="true">▾</span></button>
        <ul class="nav-dropdown">
          <li><a class="nav-dropdown-all" href="{prefix}index.html#latest">All Posts</a></li><li><a href="{prefix}index.html?category=Faith#latest">Faith</a></li><li><a href="{prefix}index.html?category=Growth#latest">Growth</a></li><li><a href="{prefix}index.html?category=Relationships#latest">Relationships</a></li><li><a href="{prefix}index.html?category=Mental%20Health#latest">Mental Health</a></li><li><a href="{prefix}index.html?category=Purpose#latest">Purpose</a></li>
        </ul>
      </li>
      <li><a class="{cls('book-notes')}" href="{prefix}book-notes.html">Book Notes</a></li>
    </ul><button aria-label="Toggle dark mode" class="dark-mode-toggle" id="darkModeToggle" type="button"><span class="dm-icon">🌙</span><span class="dm-label">Dark Mode</span></button></nav>
  </div></div>
</header>'''


def footer(prefix: str) -> str:
    return f'''<footer class="footer"><div class="container"><div class="footer-content">
  <div class="footer-section"><h2 class="footer-title">Yehezkiel's Insight</h2><p>Walking with Faith, Living with Purpose. A space for reflection, growth, and spiritual encouragement.</p><div class="footer-connect-actions"><a class="footer-social-btn" href="https://www.instagram.com/yhzrio?igsh=dnE0amZlZWlhOXYy&amp;utm_source=qr" rel="noopener noreferrer" target="_blank">📸 Follow on Instagram</a></div></div>
  <div class="footer-section"><h2 class="footer-title">Continue</h2><ul class="footer-links"><li><a href="{prefix}index.html">Home</a></li><li><a href="{prefix}index.html#latest">All Posts</a></li><li><a href="{prefix}book-notes.html">Book Notes</a></li><li><a href="{prefix}about.html">About</a></li></ul></div>
</div><div class="footer-bottom"><p>© 2026 Yehezkiel's Insight — Walking with Faith, Living with Purpose.</p></div></div></footer>'''


def cover(book: dict, heading_tag: str = "p") -> str:
    return f'''<div class="book-note-cover {book['theme_class']}">
  <span class="cover-no">BOOK NOTES #{book['no']}</span><span class="cover-theme">{html.escape(book['theme'])}</span>
  <{heading_tag} class="cover-title">{html.escape(book['title'])}</{heading_tag}><p class="cover-author">{html.escape(book['author'])}</p>
</div>'''


def series_nav(current: str) -> str:
    links = []
    for book in BOOKS:
        current_cls = " current" if book["slug"] == current else ""
        current_attr = ' aria-current="page"' if current_cls else ""
        links.append(f'<a class="{current_cls.strip()}" href="{book["slug"]}.html"{current_attr}><strong>#{book["no"]} · {html.escape(book["theme"])}</strong>{html.escape(book["title"])}</a>')
    return "".join(links)


def toc_html(toc: list[tuple[str, str]]) -> str:
    return "".join(f'<li><a href="#{section_id}">{html.escape(title)}</a></li>' for section_id, title in toc)


def book_page(book: dict, document: DocumentObject) -> str:
    body, toc = render_docx_body(document)
    word_count = count_words(document)
    read_time = math.ceil(word_count / 225)
    deck = extract_deck(document)
    deck_note = f'<div class="article-note">{html.escape(deck)}</div>' if deck else ""
    index = next(i for i, item in enumerate(BOOKS) if item["slug"] == book["slug"])
    prev_link = BOOKS[index - 1] if index > 0 else None
    next_link = BOOKS[index + 1] if index < len(BOOKS) - 1 else None
    end_links = []
    if prev_link:
        end_links.append(f'<a class="article-endlink prev" href="{prev_link["slug"]}.html"><small>Previous Book Note</small><strong>← #{prev_link["no"]} {html.escape(prev_link["title"])}</strong></a>')
    if next_link:
        end_links.append(f'<a class="article-endlink next" href="{next_link["slug"]}.html"><small>Next Book Note</small><strong>#{next_link["no"]} {html.escape(next_link["title"])} →</strong></a>')
    if not next_link:
        end_links.append('<a class="article-endlink next" href="../book-notes.html"><small>Keep Reading</small><strong>Explore all Book Notes →</strong></a>')

    description = f"{book['question']} Reflections on {book['title']} by {book['author']}, through faith and real life."
    schema = {
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": book["title"],
        "description": description, "datePublished": "2026-09-04", "dateModified": "2026-09-04",
        "mainEntityOfPage": f"https://yhzinsight.vercel.app/book-notes/{book['slug']}.html",
        "author": {"@type": "Person", "name": "Yehezkiel"},
        "publisher": {"@type": "Organization", "name": "Yehezkiel's Insight"},
        "about": {"@type": "Book", "name": book["title"], "author": {"@type": "Person", "name": book["author"]}},
    }
    return f'''<!DOCTYPE html>
<html lang="id"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>{html.escape(book['title'])} — Book Notes — Yehezkiel's Insight</title>
<meta name="description" content="{html.escape(description, quote=True)}"/><link rel="canonical" href="https://yhzinsight.vercel.app/book-notes/{book['slug']}.html"/>
<meta property="og:type" content="article"/><meta property="og:title" content="{html.escape(book['title'], quote=True)} — Book Notes"/><meta property="og:description" content="{html.escape(book['question'], quote=True)}"/><meta property="og:url" content="https://yhzinsight.vercel.app/book-notes/{book['slug']}.html"/><meta property="og:site_name" content="Yehezkiel's Insight"/><meta name="twitter:card" content="summary"/>
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"/><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/><link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500&amp;family=Plus+Jakarta+Sans:wght@300;400;500;600;700&amp;display=swap" rel="stylesheet"/>
<link rel="stylesheet" href="../assets/css/main.css"/><link rel="stylesheet" href="../assets/css/article.css"/><link rel="stylesheet" href="../assets/css/book-notes.css"/></head>
<body class="article-page book-notes-page"><div id="reading-progress" aria-hidden="true"></div>{nav('../','book-notes')}
<main class="article-main"><div class="container">
  <section class="book-article-hero">{cover(book)}<div><p class="book-article-kicker">Book Notes #{book['no']} · {html.escape(book['theme'])}</p><h1 class="book-article-title">{html.escape(book['title'])}</h1><p class="book-article-subtitle">{html.escape(book['subtitle'])}</p><div class="book-article-meta"><span>✍️ Yehezkiel</span><span>•</span><span>{html.escape(book['author'])}</span><span>•</span><span>🗓️ 04 Sep 2026</span><span>•</span><span>📖 {read_time} min read</span></div></div></section>
  <div class="article-layout"><div>
    <section class="book-central-question"><small>The question I carried</small><p>{html.escape(book['question'])}</p></section>
    <article class="article-card"><div class="article-body book-article-body">{deck_note}{body}</div></article>
    <section class="article-reflection"><p>{html.escape(book['question'])}</p></section><nav class="article-endnav" aria-label="Book Notes navigation">{''.join(end_links)}</nav>
  </div><aside class="article-side">
    <div class="article-side-card"><h2 class="article-side-title">Book Notes Series</h2><div class="book-series-nav">{series_nav(book['slug'])}</div></div>
    <div class="article-side-card toc-card"><h2 class="article-side-title">In This Note</h2><ul class="article-toc">{toc_html(toc)}</ul></div>
    <div class="article-side-card"><h2 class="article-side-title">About the note</h2><p class="side-note-copy">{html.escape(book['topics'])}</p><div class="article-share"><a href="https://wa.me/?text={html.escape(book['title'].replace(' ','%20'))}%20%E2%80%94%20https%3A%2F%2Fyhzinsight.vercel.app%2Fbook-notes%2F{book['slug']}.html" target="_blank" rel="noopener noreferrer">WhatsApp</a><button id="copyArticleLink" type="button">Copy link</button></div></div>
  </aside></div>
</div></main>{footer('../')}<script src="../assets/js/main.js"></script><script src="../assets/js/article.js"></script></body></html>'''


def wisdom_page(document: DocumentObject) -> str:
    body, toc = render_docx_body(document)
    read_time = math.ceil(count_words(document) / 225)
    schema = {"@context":"https://schema.org","@type":"BlogPosting","headline":"The Wisdom Blueprint","description":"Building a life that withstands the storms through faith, discernment, relationships, humility, and wisdom in the ordinary.","datePublished":"2026-09-04","dateModified":"2026-09-04","mainEntityOfPage":"https://yhzinsight.vercel.app/posts/the-wisdom-blueprint.html","author":{"@type":"Person","name":"Yehezkiel"},"publisher":{"@type":"Organization","name":"Yehezkiel's Insight"}}
    return f'''<!DOCTYPE html><html lang="id"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>The Wisdom Blueprint — Yehezkiel's Insight</title><meta name="description" content="Building a life that withstands the storms through faith, discernment, relationships, humility, and wisdom in the ordinary."/><link rel="canonical" href="https://yhzinsight.vercel.app/posts/the-wisdom-blueprint.html"/>
<meta property="og:type" content="article"/><meta property="og:title" content="The Wisdom Blueprint — Yehezkiel's Insight"/><meta property="og:description" content="Building a Life That Withstands the Storms"/><meta property="og:url" content="https://yhzinsight.vercel.app/posts/the-wisdom-blueprint.html"/><meta property="og:site_name" content="Yehezkiel's Insight"/><meta name="twitter:card" content="summary"/><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"/><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin/><link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500&amp;family=Plus+Jakarta+Sans:wght@300;400;500;600;700&amp;display=swap" rel="stylesheet"/><link rel="stylesheet" href="../assets/css/main.css"/><link rel="stylesheet" href="../assets/css/article.css"/></head>
<body class="article-page accent-gold"><div id="reading-progress" aria-hidden="true"></div>{nav('../','posts')}
<main class="article-main"><div class="container"><section class="article-hero"><div class="article-hero-inner"><div class="article-eyebrow"><span class="article-chip">Growth</span><span class="article-chip article-series-chip">Faith · Wisdom · Purpose</span></div><h1 class="article-title">The Wisdom Blueprint</h1><p class="article-subtitle">Building a Life That Withstands the Storms</p><div class="article-meta"><span>✍️ Yehezkiel</span><span>•</span><span>🗓️ 04 Sep 2026</span><span>•</span><span>📖 {read_time} min read</span></div></div></section>
<div class="article-layout"><div><article class="article-card"><div class="article-body">{body}</div></article><section class="article-reflection"><p>What are you building before the storm comes?</p></section><nav class="article-endnav" aria-label="Article navigation"><a class="article-endlink prev" href="who-im-becoming.html"><small>Previous Reflection</small><strong>← Who I'm Becoming</strong></a><a class="article-endlink next" href="../book-notes.html"><small>Keep Exploring</small><strong>Read Book Notes →</strong></a></nav></div>
<aside class="article-side"><div class="article-side-card toc-card"><h2 class="article-side-title">In This Reflection</h2><ul class="article-toc">{toc_html(toc)}</ul></div><div class="article-side-card"><h2 class="article-side-title">Themes</h2><p class="side-note-copy">Faith · Growth · Wisdom · Purpose</p><div class="article-share"><a href="https://wa.me/?text=The%20Wisdom%20Blueprint%20%E2%80%94%20https%3A%2F%2Fyhzinsight.vercel.app%2Fposts%2Fthe-wisdom-blueprint.html" target="_blank" rel="noopener noreferrer">WhatsApp</a><button id="copyArticleLink" type="button">Copy link</button></div></div></aside></div>
</div></main>{footer('../')}<script src="../assets/js/main.js"></script><script src="../assets/js/article.js"></script></body></html>'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", type=Path, required=True)
    parser.add_argument("--site", type=Path, required=True)
    args = parser.parse_args()
    output_dir = args.site / "book-notes"
    output_dir.mkdir(parents=True, exist_ok=True)
    for book in BOOKS:
        document = Document(args.docs / book["file"])
        (output_dir / f"{book['slug']}.html").write_text(book_page(book, document), encoding="utf-8")
    wisdom_source = args.docs / "The_Wisdom_Blueprint_Upgraded_YHZ_Insight(1).docx"
    (args.site / "posts" / "the-wisdom-blueprint.html").write_text(wisdom_page(Document(wisdom_source)), encoding="utf-8")


if __name__ == "__main__":
    main()
