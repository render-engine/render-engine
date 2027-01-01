---
title: "Building your Site"
description: "Learn how to build your finished Render Engine site, find errors, and put the site online."
date: December 27, 2026
tags: ["building", "site-generation", "deployment", "render-engine"]
---

You've created your [layout], [pages][creating a page] and [collections][creating a collection]. Now you can build the
finished site and put it online.

The `render-engine` commands on this page need the [Render Engine CLI][render-engine-cli]. If you kept the default
answers in `render-engine init`, your site already has it. If not, add it from your site's folder:

```bash
uv add render-engine-cli # uv
pip install render-engine-cli # pip
```

If you're using pip, activate your virtual environment first. Don't want to use the CLI? See [Build without the CLI].

## Preview while you work

`serve` builds your site and shows it at `http://localhost:8000`. With `--reload`, it builds the site again every time
you change something in `content/`, `templates/` or `static/`:

```bash
uv run render-engine serve --reload # uv
render-engine serve --reload # pip
```

Refresh the page in your browser to see the change. If you change `app.py`, stop the server with `Ctrl+C` and start it
again.

If port 8000 is already in use, choose another one with `--port`, for example `--port 8080`.

!!! Note
    `serve` is only for previewing your site on your own computer. Don't use it to put your site online.

## Build the finished site

### Set your site's address

Before you build the site for the internet, check `SITE_URL` in `app.py`. Render Engine uses it for the links in your
RSS feeds, so it has to be your site's real address:

```python
"SITE_URL": "https://my-awesome-website.com",
```

### Run the build

```bash
uv run render-engine build --clean # uv
render-engine build --clean # pip
```

The finished site is now in the `output` folder. `--clean` empties that folder first. Without it, pages you've deleted
or renamed stay in `output` and end up online.

The CLI finds your site through `pyproject.toml`. If your project doesn't have that configuration, tell the CLI which
file and which `Site` object to use:

```bash
uv run render-engine build --module-site app:app # uv
render-engine build --module-site app:app # pip
```

See [Check the configuration] for more.

### Build without the CLI

You can also run your app file:

```bash
uv run python app.py # uv
python app.py # pip
```

This works because of the last lines in `app.py`, which build the site by calling `render()`:

```python
if __name__ == "__main__":
    app.render()
```

This doesn't empty the `output` folder. Delete the folder yourself before you build the finished site.

## If something goes wrong

Some problems stop the build, for example a blog post without a `date`. The last line of the error tells you what to
fix.

With other problems, for example a template that doesn't exist, the rest of the site is still built and only the broken
page is missing. Render Engine then writes the details to a file in `output` with a name like `error_1798371881.log`.

!!! Note
    Before you put your site online, check that there's no `error_` file in `output`. If there is one, fix the problem and
    build again with `--clean`.

## Put your site online

Your finished site is a folder of HTML, CSS and other files. It doesn't need Python or a database, so any host for
static sites works, for example [GitHub Pages], [Netlify] or [Cloudflare Pages]. Upload everything **inside** the
`output` folder, so that `index.html` is at the top level.

!!! Note
    The links in the templates start with `/`, for example `/static/style.css`. They only work if your site is at the top
    of its address, such as `https://example.com/`, and not in a subfolder, such as `https://example.com/my-site/`. On
    GitHub Pages, use a repository named `<username>.github.io` or your own domain.

That's it, you've built your first site with Render Engine! To learn more, see the pages about [templates], [plugins]
and [themes].

[check the configuration]: installation.md#check-the-configuration
[cloudflare pages]: https://pages.cloudflare.com/
[creating a collection]: creating-a-collection.md
[creating a page]: creating-a-page.md
[github pages]: https://docs.github.com/en/pages
[layout]: layout.md
[netlify]: https://www.netlify.com/
[plugins]: ../plugins.md
[templates]: ../templates.md
[themes]: ../theme_management.md
[build without the cli]: #build-without-the-cli
[render-engine-cli]: https://github.com/render-engine/render-engine-cli
