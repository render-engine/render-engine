---
title: "Creating a Collection"
description: "Learn how to build many pages from a folder of files with a Render Engine collection, and how to create a blog."
date: December 27, 2026
tags: ["collections", "blog", "template-variables", "render-engine"]
---

A `Collection` builds many pages from a folder of files. All its pages share the same settings, such as the template,
so you only write them once. In this chapter you'll add a collection of heroes to your site.

If you haven't added a single page yet, start with [Creating a Page].

## Add the content

Create a folder called `heroes` in `content/`, with one file for each page:

```text
content
└── heroes
    ├── hulk.md
    └── spiderman.md
```

Each file has its own attributes and content. This is `content/heroes/spiderman.md`:

```markdown
---
title: Spiderman
slug: spiderman
alias: Peter Parker
---

I'm a photographer for the Daily Bugle. I'm also a **superhero**.
```

And this is `content/heroes/hulk.md`:

```markdown
---
title: The Incredible Hulk
slug: hulk
alias: Bruce Banner
---

I'm a scientist. I'm also a **superhero**.
```

## Add the collection

Add a new class to `app.py`, above the `if __name__ == "__main__":` line:

```python
@app.collection
class Heroes(Collection):
    content_path = "content/heroes"
    routes = ["heroes"]
    template = "page.html"
    Parser = MarkdownPageParser
    has_archive = True
```

- `@app.collection` adds the collection to your site.
- `content_path` is the folder with the content files. Every `.md` and `.html` file in it becomes a page.
- `routes` is the folder in `output/` where the pages are written.
- `template` is the template used for each page.
- `Parser` is needed here because the files are Markdown. The default parser is for HTML and doesn't convert Markdown.
  `MarkdownPageParser` also works with HTML files, so you can mix both types in one folder.
- `has_archive` creates the archive, a page that lists everything in the collection.

If your `app.py` doesn't import `Collection` or `MarkdownPageParser` yet, add them at the top:

```python
from render_engine import Collection
from render_engine.parsers import MarkdownPageParser
```

When you build your site, you get these pages:

| Page | Address |
| --- | --- |
| Spiderman | `/heroes/spiderman.html` |
| The Incredible Hulk | `/heroes/hulk.html` |
| The archive | `/heroes/heroes.html` or `/heroes/` |

The archive is named after the class, here `Heroes`. The collection also gets an RSS feed, `/heroes.rss`.

!!! NOTE
    Don't leave out `routes`. Without it, the archive is also written to `output/index.html` and can replace your homepage.

To add another hero, add another file to the folder. You don't need to change `app.py`.

## Add the collection to the menu

As with pages, add a link to `NAVIGATION` in `app.py`:

```python
{"name": "Heroes", "url": "/heroes/heroes.html"},
```

## Use your own template

The template can use the attributes from each file, such as `alias`. For values that are the same for the whole
collection, use `template_vars`:

```python
@app.collection
class Heroes(Collection):
    content_path = "content/heroes"
    routes = ["heroes"]
    template = "hero.html"
    Parser = MarkdownPageParser
    has_archive = True
    template_vars = {"publisher": "Marvel"}
```

Then create `templates/hero.html`:

```html
{% extends "_base.html" %}
{% block content %}
<div class="container">
    <h1>{{ title }}</h1>
    <p>Also known as {{ alias }}. Published by {{ collection.publisher }}.</p>
    {{ content }}
</div>
{% endblock %}
```

!!! Note
    Variables from the collection's `template_vars` need `collection.` in front of them. Attributes from the content file
    don't.

## Sort the archive

The archive is sorted by title. To change that, add these attributes to your collection:

- `sort_by`: the attribute to sort by, for example `sort_by = "alias"`
- `sort_reverse`: set it to `True` to reverse the order

Every file in the collection needs the attribute you sort by. If one doesn't have it, the build fails.

## Create a blog

`Blog` is a collection made for posts. It has an archive by default and sorts posts by date, with the newest first.
If you chose to include a blog when you created your site, it's already in your `app.py`:

```python
@app.collection
class Blog(BaseBlog):
    content_path = "content/blog"
    routes = ["blog"]
    Parser = MarkdownPageParser
    template = "page.html"
```

`BaseBlog` is Render Engine's `Blog`, imported under another name so your own class can be called `Blog`:

```python
from render_engine import Blog as BaseBlog
```

Every post needs a `date`:

```markdown
---
title: My First Post
slug: my-first-post
date: 2026-12-27
---

Hello, world!
```

You can also create a post with the CLI. `--include-date` adds the date for you:

```bash
uv run render-engine new-entry --collection blog --filename my-new-post.md --title "My new post" --include-date # uv
render-engine new-entry --collection blog --filename my-new-post.md --title "My new post" --include-date # pip
```

### Show the latest posts

The archive lists all your posts. To show only the newest ones, use the blog's `latest()` method in a template. Add a
page to `app.py`:

```python
@app.page
class Latest(Page):
    title = "Latest posts"
    slug = "latest"
    template = "latest.html"
```

Then create `templates/latest.html`:

```html
{% extends "_base.html" %}
{% block content %}
<div class="container">
    <h1>{{ title }}</h1>
    {% for post in routes["blog"].latest(5) %}
    <div>
        <a href="{{ post.url_for() }}">{{ post.title }}</a>
        ({{ post.date | format_datetime("%d %B %Y") }})
    </div>
    {% endfor %}
</div>
{% endblock %}
```

`routes` holds all the pages and collections of your site, and `"blog"` is the slug of your `Blog` class. The page is
built as `/latest.html` and shows the five newest posts. You can also put the `{% for %}` loop in
`templates/index.html` to show them on your home page.

### Turn off the archive

If you only want to show the latest posts, and no list of all of them, set `has_archive` to `False` in your `Blog`
class:

```python
@app.collection
class Blog(BaseBlog):
    content_path = "content/blog"
    routes = ["blog"]
    Parser = MarkdownPageParser
    template = "page.html"
    has_archive = False
```

!!! Note
    If you've built your site before, the old archive page is still in `output`. Build again with `--clean` to remove it,
    and delete its link from `NAVIGATION` in `app.py`.

The posts and the RSS feed are still built.

!!! Note
    Without the archive, `/blog/blog.html` doesn't exist. Remove the links to it from `NAVIGATION` in `app.py` and from
    `templates/index.html`.

For all the attributes a collection can have, see [Collection].

### Continue to [Extending Render Engine]

[collection]: ../collection.md
[creating a page]: creating-a-page.md
[extending render engine]: extending-render-engine.md
