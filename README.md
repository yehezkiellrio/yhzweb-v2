# Yehezkiel's Insight

Static editorial website for YHZ Insight: personal reflections on faith, growth,
relationships, mental health, purpose, and books.

## Content architecture

- `index.html` — homepage, regular-post archive, filters, and latest Book Notes
- `about.html` — positioning, editorial themes, and author introduction
- `book-notes.html` — dedicated landing page for the Book Notes pillar
- `book-notes/` — seven long-form reading reflections
- `posts/` — regular reflections, including `the-wisdom-blueprint.html`

Book Notes follows this editorial idea:

> YHZ doesn't review books. YHZ reflects through books.

## Run locally

The published site is plain HTML, CSS, and JavaScript. No build step is needed.
Open `index.html`, or serve the folder with any static web server.

For example:

```bash
python3 -m http.server 8000
```

Then open `http://localhost:8000`.

## Design system

- Cream, teal, and gold editorial palette
- Cormorant Garamond for display type
- Plus Jakarta Sans for body copy and interface labels
- Responsive layouts, dark mode, keyboard-accessible dropdown navigation
- Dedicated cover-led visual language for Book Notes

## Deployment

Upload the folder contents to any static host, including Vercel. Keep the current
folder structure because article links use relative paths.

Built by YHZ.
