---
title: "Simple Site Layout"
description: "Learn the basic structure of a Render Engine site: its files and folders, and how app.py puts them together."
date: December 27, 2026
tags: ["site", "layout", "render-engine"]
---

Render Engine has a very simple site layout. This is the site `render-engine init` creates with the default answers.
If you haven't created your site yet, start with [Installation and Creating an App].

```text
my-awesome-website
├── app.py # your site's settings, pages and collections
├── content # the content of your pages and blog posts
│   ├── blog
│   │   └── example_blog_post.md
│   └── pages
│       └── example_page.html
├── pyproject.toml # your site's dependencies and the CLI configuration
├── README.md # how to build and preview your site
├── static # CSS, images and other files copied as they are
│   ├── favicon.png
│   ├── render-engine-logo.png
│   └── style.css
└── templates # how your pages look
    ├── _base.html
    ├── archive.html
    ├── index.html
    └── page.html
```

!!! Note
    Your site can look a little different. If you chose another app file name, you have that file instead of `app.py`.
    If you left out the example blog or collection, its folder in `content/` isn't there.

## The app file

`app.py` defines your whole site:

```python
from render_engine import (
    Page,
    Site,
    Collection,
    Blog as BaseBlog,
)
from render_engine.parsers import MarkdownPageParser


app = Site()
app.output_path = "output"

app.site_vars.update(
    {
        "SITE_TITLE": "My Awesome Website",
        "SITE_URL": "https://example.com",
        "NAVIGATION": [
            {"name": "Home", "url": "/"},
            {"name": "Collection Page", "url": "/pages/pages.html"},
            {"name": "Blog", "url": "/blog/blog.html"},
        ],
    }
)


@app.page
class Index(Page):
    template = "index.html"


@app.collection
class Pages(Collection):
    content_path = "content/pages"
    routes = ["pages"]  # route to Collection page
    template = "page.html"
    has_archive = True


@app.collection
class Blog(BaseBlog):
    content_path = "content/blog"
    routes = ["blog"]  # route to Blog page
    Parser = MarkdownPageParser
    template = "page.html"


if __name__ == "__main__":
    app.render()
```

The next sections go through it step by step.

### The site

`app = Site()` creates your site. Everything else in the file is added to this object. `output_path` is the folder
where the finished site is written.

If you rename `app.py` or the `app` variable, update `pyproject.toml` to match. See [Check the configuration].

### Site variables

`site_vars` are values you can use in all your templates. `SITE_TITLE` and `SITE_URL` are built in, and you can add
your own. `NAVIGATION` is one of those: `templates/_base.html` uses it to build the menu.

For example, add a variable to the dictionary in `app.site_vars.update()`:

```python
"AUTHOR": "Peter Parker",
```

and use it in any template:

```html
<p>Written by {{ AUTHOR }}</p>
```

### Pages

A `Page` is a single webpage. `@app.page` adds it to your site. The `Index` page uses the template
`templates/index.html` and becomes `output/index.html`, your home page.

The name of the built file comes from the page's `slug`. If there's no `slug`, Render Engine uses the `title`, and
then the name of the class.

!!! Note
    If you give your home page a `title`, also set `slug = "index"`. Otherwise a page with the title "Welcome" is built
    as `welcome.html`, and your site has no home page.

Learn more in [Creating a Page].

### Collections

A `Collection` is a group of pages that share the same settings. `@app.collection` adds it to your site, and every
file in its `content_path` becomes a page:

- `content_path`: the folder with the content files
- `routes`: the folder in `output/` where the pages are written
- `template`: the template used for each page
- `has_archive`: also creates a page that lists everything in the collection
- `Parser`: how the content is read. Without it, the content has to be HTML

The two example collections show the difference:

| Collection | Example file | `Parser` in `app.py` |
| --- | --- | --- |
| `Pages` | `example_page.html` | Not set. The default parser is for HTML and keeps the content as it is. |
| `Blog` | `example_blog_post.md` | `Parser = MarkdownPageParser`, which turns Markdown into HTML. |

!!! Note
    Markdown is never converted automatically, not even in `.md` files. To use Markdown in a page or a collection,
    add `Parser = MarkdownPageParser` to its class in `app.py`.

Every collection also gets an RSS feed.

`Blog` is a built-in collection made for posts. It has an archive page by default and shows the newest posts first.
It's imported as `BaseBlog` so that your own class can be called `Blog`.

!!! Note
    Keep the `routes` setting. Without it, the archive page is written to `output/index.html` and replaces your home page.

Learn more in [Creating a Collection].

## Content

Content files can be HTML (`.html`) or Markdown (`.md`). Markdown only works if the `Page` or `Collection` that uses the
file has `Parser = MarkdownPageParser`. In your new site, that's `Blog` but not `Pages`. If you want to write Markdown in
`content/pages`, add the parser to `Pages` first. Your HTML files will still work.

Each file has two parts: attributes between the `---` lines, and the content below them. This is a shorter version of
`content/blog/example_blog_post.md`:

```markdown
---
title: "This is a Sample Blog Post"
slug: "example-blog-post"
date: 2023-01-01T00:00:00Z
---

This page was written in markdown and parsed using the `MarkdownPageParser`.
```

To add a page or a post, create a new file in the right folder, or use the CLI:

```bash
uv run render-engine new-entry --filename my-new-post.md --title "My new post" --include-date
```

This creates the file in your default collection and opens it in the editor set in your `EDITOR` environment variable.
`--include-date` adds today's date, which blog posts need for sorting. Use `--collection` to pick a different
collection.

## Templates

Templates decide how your pages look. They use [Jinja], so you can use variables such as `{{ title }}` and
`{{ content }}` in them:

- `_base.html`: the parts every page shares, such as the header, menu and footer
- `index.html`: your home page
- `page.html`: a single page or blog post
- `archive.html`: the list of pages in a collection

Learn more in [Templates].

## Static files

Everything in `static/` is copied to `output/static/` without changes. Use it for CSS, images and JavaScript, and link
to the files with `/static/`, for example `/static/style.css`.

## The built site

When you build your site, Render Engine writes it to `output/`:

| Source | Built page |
| --- | --- |
| `Index` in `app.py` | `output/index.html` |
| `content/pages/example_page.html` | `output/pages/example-page.html` |
| `content/blog/example_blog_post.md` | `output/blog/example-blog-post.html` |
| `Pages` archive | `output/pages/pages.html` |
| `Blog` archive | `output/blog/blog.html` |
| `Pages` RSS feed | `output/pages.rss` |
| `Blog` RSS feed | `output/blog.rss` |

Don't edit the files in `output/`, because the next build overwrites them.

## Plugins and themes

You can add more features to your site with [plugins], and a different look with [themes].

### Continue to [Creating a Page]

[check the configuration]: installation.md#check-the-configuration
[creating a collection]: creating-a-collection.md
[creating a page]: creating-a-page.md
[installation and creating an app]: installation.md
[jinja]: https://jinja.palletsprojects.com/
[plugins]: ../plugins.md
[templates]: ../templates.md
[themes]: ../theme_management.md
