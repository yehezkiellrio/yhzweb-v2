#!/usr/bin/env python3
"""Apply shared navigation, language, fonts, and metadata to legacy static pages."""

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
POSTS = sorted((ROOT / "posts").glob("*.html"))
TARGETS = [ROOT / "404.html", *[p for p in POSTS if p.name != "the-wisdom-blueprint.html"]]


def navigation(prefix: str, posts_active: bool) -> str:
    active = " active" if posts_active else ""
    return f'''<nav class="nav" aria-label="Primary navigation">
          <ul class="nav-list">
            <li><a class="nav-link" href="{prefix}index.html">Home</a></li>
            <li><a class="nav-link" href="{prefix}about.html">About</a></li>
            <li class="nav-item-dropdown"><button class="nav-link nav-dropdown-toggle{active}" type="button" aria-expanded="false">Posts <span class="nav-chevron" aria-hidden="true">▾</span></button><ul class="nav-dropdown">
              <li><a class="nav-dropdown-all" href="{prefix}index.html#latest">All Posts</a></li>
              <li><a href="{prefix}index.html?category=Faith#latest">Faith</a></li><li><a href="{prefix}index.html?category=Growth#latest">Growth</a></li><li><a href="{prefix}index.html?category=Relationships#latest">Relationships</a></li><li><a href="{prefix}index.html?category=Mental%20Health#latest">Mental Health</a></li><li><a href="{prefix}index.html?category=Purpose#latest">Purpose</a></li>
            </ul></li>
            <li><a class="nav-link" href="{prefix}book-notes.html">Book Notes</a></li>
          </ul>
        </nav>'''


for path in TARGETS:
    text = path.read_text(encoding="utf-8")
    prefix = "../" if path.parent.name == "posts" else ""
    is_post = path.parent.name == "posts"

    text = re.sub(r'<html lang="[^"]+">', '<html lang="id">', text, count=1)
    text = re.sub(
        r'(<div class="logo">\s*)<h1>(<a[^>]*>.*?</a>)</h1>',
        r'\1<p class="site-name">\2</p>',
        text,
        count=1,
        flags=re.S,
    )

    nav_pattern = r'<nav class="nav">.*?</nav>'
    text = re.sub(nav_pattern, navigation(prefix, is_post), text, count=1, flags=re.S)

    # Some legacy pages placed the dark-mode button beside the nav. Keep one
    # accessible control, inside the header navigation.
    external_button = re.compile(
        r'\s*<button id="darkModeToggle" class="dark-mode-toggle" type="button" aria-label="Toggle dark mode">.*?</button>',
        re.S,
    )
    text = external_button.sub('', text, count=1)
    first_nav_close = text.find('</nav>')
    if first_nav_close >= 0 and 'id="darkModeToggle"' not in text[:first_nav_close]:
        button = ('<button id="darkModeToggle" class="dark-mode-toggle" type="button" '
                  'aria-label="Toggle dark mode"><span class="dm-icon">🌙</span>'
                  '<span class="dm-label">Dark Mode</span></button>')
        text = text[:first_nav_close] + button + text[first_nav_close:]

    # Align the old pages with the current editorial type system.
    text = re.sub(
        r'https://fonts\.googleapis\.com/css2\?family=Inter[^"\']+',
        'https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500&amp;family=Plus+Jakarta+Sans:wght@300;400;500;600;700&amp;display=swap',
        text,
        count=1,
    )
    text = text.replace('"Playfair Display", serif', '"Cormorant Garamond", Georgia, serif')
    text = text.replace("'Playfair Display', serif", "'Cormorant Garamond', Georgia, serif")
    text = text.replace('"Inter", sans-serif', '"Plus Jakarta Sans", system-ui, sans-serif')
    text = text.replace("'Inter', sans-serif", "'Plus Jakarta Sans', system-ui, sans-serif")
    text = text.replace(
        'href="#" class="social-link">Instagram</a>',
        'href="https://www.instagram.com/yhzrio?igsh=dnE0amZlZWlhOXYy&amp;utm_source=qr" class="social-link" target="_blank" rel="noopener noreferrer">Instagram</a>',
    )

    if is_post and 'rel="canonical"' not in text:
        canonical = f'  <link rel="canonical" href="https://yhzinsight.vercel.app/posts/{path.name}" />\n'
        text = text.replace('</head>', canonical + '</head>', 1)

    path.write_text(text, encoding="utf-8")
