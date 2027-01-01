---
title: "Extending Render Engine"
description: "Extend your Render Engine site with themes, plugins and content managers, and write your first plugin."
date: December 27, 2026
tags: ["customization", "themes", "plugins", "render-engine"]
---

Your site works without any extras, so you can skip this chapter and come back later. When you want more, there are
three ways to extend Render Engine:

- **Themes** change how your site looks.
- **Plugins** add steps while your site is being built.
- **Content managers** change where your content comes from.

You can write your own or install ones that others have made. You'll find some of our favorites in
[The Render Engine Awesome List].

## Themes

A theme is a collection of [Jinja] templates and static files, such as CSS, that you can use on more than one site.

To use a theme, install its package and register it in `app.py`, below `app = Site()`. Here, `my_theme` stands for the
theme you've installed:

```python
from my_theme import my_theme

app.register_theme(my_theme)
```

To only change the look of your own site, you don't need a theme. Edit the files in `templates/` and `static/` instead.

Learn more in [Theme Management].

## Plugins

A plugin is a class with functions that Render Engine runs at certain moments, called hooks. For example,
`render_content` runs before each page is created, and `post_build_site` runs when the whole site is finished.

### Write your first plugin

This plugin counts the words on each page. Create a file called `my_plugins.py` next to `app.py`:

```python
from render_engine.plugins import hook_impl


class WordCount:
    default_settings = {}

    @staticmethod
    @hook_impl
    def render_content(page):
        content = getattr(page, "content", None) or ""
        page.word_count = len(content.split())
```

`@hook_impl` tells Render Engine that the function is a hook. The name of the function decides when it runs.

Then import the plugin at the top of `app.py`, and register it below `app = Site()`:

```python
from my_plugins import WordCount

app = Site()
app.register_plugins(WordCount)
```

Now every page has a `word_count` that you can use in your templates. For example, add this to `templates/page.html`,
below the title:

```html
<p>{{ word_count }} words</p>
```

!!! Note
    Register plugins **above** your pages and collections. Pages and collections only use the plugins that are already
    registered when they're added to the site.

### Use a plugin on one page or collection

To use a plugin only in one place, don't register it for the whole site. Add it to `plugins` instead:

```python
@app.collection
class Blog(BaseBlog):
    content_path = "content/blog"
    routes = ["blog"]
    Parser = MarkdownPageParser
    template = "page.html"
    plugins = [WordCount]
```

Learn more in [Plugins], including the list of all hooks and how to change a plugin's settings.

## Content managers

A content manager loads the content of a collection. The one that comes with Render Engine reads files from a folder, as
you've seen in [Creating a Collection]. You can write your own to load content from somewhere else, such as a database
or a JSON file.

Learn more in [Content Managers].

### Continue to [Building your Site]

[building your site]: building-your-site.md
[content managers]: ../content_manager.md
[creating a collection]: creating-a-collection.md
[jinja]: https://jinja.palletsprojects.com/en/stable/templates/
[plugins]: ../plugins.md
[the render engine awesome list]: https://github.com/render-engine/render-engine-awesome-list
[theme management]: ../theme_management.md
