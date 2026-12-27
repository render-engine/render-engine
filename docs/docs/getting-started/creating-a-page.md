---
title: "Creating a Page"
description: "Learn how to add a page to your Render Engine site, with content from app.py or from a file, and how to use your own template."
date: December 27, 2026
tags: ["pages", "jinja2", "content-management", "render-engine"]
---

A `Page` is a single webpage on your site, such as your home page or an "About" page. In this chapter you'll add an
"About" page to the site from [Simple Site Layout].

## Add a page

Your `app.py` already has one page, the home page:

```python
@app.page
class Index(Page):
    template = "index.html"
```

To add another one, write a new class below it:

```python
@app.page
class About(Page):
    title = "About Me"
    slug = "about"
    template = "page.html"
    content = "I am a person who likes to write about things."
```

- `@app.page` adds the page to your site.
- `title` is the title shown on the page. If you leave it out, it's the name of the class.
- `slug` is the name of the built file, here `about.html`. If you leave it out, it's made from the title.
- `template` is the file in `templates/` that decides how the page looks. `page.html` comes with your new site.
- `content` is the text of the page.

Build and serve your site, then open `http://localhost:8000/about.html`:

```bash
uv run render-engine serve
```

## Add the page to the menu

New pages aren't added to the menu automatically. Add yours to `NAVIGATION` in `app.py`:

```python
"NAVIGATION": [
    {"name": "Home", "url": "/"},
    {"name": "About", "url": "/about.html"},
    # ...the other links
],
```

## Keep the content in a file

For longer pages, it's easier to keep the content in its own file. It can be a Markdown file (`.md`) or an HTML file
(`.html`). This example uses Markdown. Create `content/about.md`:

```markdown
---
title: About Me
slug: about
name: Peter Parker
alias: Spiderman
---

I'm a web developer and I like to write about things.

When there's trouble, I'm there to **save the day**!
```

The part between the `---` lines holds the attributes of the page. The rest is its content.

Then change the `About` class so it uses the file:

```python
@app.page
class About(Page):
    template = "page.html"
    content_path = "content/about.md"
    Parser = MarkdownPageParser
```

`content_path` replaces `content`, and `title` and `slug` now come from the file. If you set an attribute in both
places, the one in the file is used.

The default parser is for HTML. Because this file is Markdown, the class needs `Parser = MarkdownPageParser`, which turns
Markdown into HTML. `app.py` already imports it if your site has the example blog. If not, add this line at the top:

```python
from render_engine.parsers import MarkdownPageParser
```

!!! Note
    Without this line, the Markdown isn't converted, even though the file ends in `.md`. Your page would show the `**`
    around the words. See [Parsers] for more.

### Use an HTML file

An HTML file works the same way, with the attributes between the `---` lines. For example, `content/about.html`:

```html
---
title: About Me
slug: about
name: Peter Parker
alias: Spiderman
---

<p>I'm a web developer and I like to write about things.</p>

<p>When there's trouble, I'm there to <strong>save the day</strong>!</p>
```

The default parser is for HTML, so you don't need to set a `Parser`:

```python
@app.page
class About(Page):
    template = "page.html"
    content_path = "content/about.html"
```

## Use your own template

Templates are written in [Jinja], a template language that mixes HTML with values from your page. You'll mostly use:

- `{{ title }}`: shows the value of a variable
- `{% extends %}` and `{% block %}`: reuse another template and fill in parts of it

A template can use every attribute from the content file, including ones you made up, such as `name` and `alias`.
Create `templates/about.html`:

```html
{% extends "_base.html" %}
{% block content %}
<div class="container">
    <h1>{{ title }}</h1>
    <p>{{ name }}, also known as {{ alias }}</p>
    {{ content }}
</div>
{% endblock %}
```

`{% extends "_base.html" %}` adds the header, menu and footer that all your pages share.

Then use it in `app.py`:

```python
@app.page
class About(Page):
    template = "about.html"
    content_path = "content/about.md"
    Parser = MarkdownPageParser
```

!!! Note
    Variables such as `{{ name }}` work in templates, not in the content file. There, they're shown as plain text.

### Set variables in app.py

If your page has no content file, put your own variables in `template_vars`:

```python
@app.page
class About(Page):
    title = "About Me"
    slug = "about"
    template = "about.html"
    content = "I'm a web developer and I like to write about things."
    template_vars = {
        "name": "Peter Parker",
        "alias": "Spiderman",
    }
```

Templates can also use your site variables, such as `{{ SITE_TITLE }}`. See [Templates] for more, including the filters
Render Engine adds to Jinja.

For all the attributes a page can have, see [Page].

### Continue to [Creating a Collection]

[creating a collection]: creating-a-collection.md
[jinja]: https://jinja.palletsprojects.com/en/stable/templates/
[page]: ../page.md
[parsers]: ../parsers.md
[simple site layout]: layout.md
[templates]: ../templates.md
