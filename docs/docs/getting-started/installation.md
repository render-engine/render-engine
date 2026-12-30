---
title: "Installing Render Engine and Creating Your First Site"
description: "Instructions for installing Render Engine, and creating and testing your first site."
date: December 27, 2026
tags: ["installation", "render-engine", "initialization", "cli"]
---

To use Render Engine, you must have Python 3.11 or greater (supporting Python 3.11, 3.12, 3.13, 3.14, and 3.15)
installed.

- Linux/MacOS: Download Python from [python.org].
- Windows: Install Python using [pymanager on Microsoft Store][ms-store], which manages Python installations.

## Create your site

The easiest way to start is the `render-engine init` command from the [Render Engine CLI][render-engine-cli].
It asks a few questions and creates a new folder with a ready-to-use site.

Choose **one** of the options below. The new folder is named after your site title, so replace
`my-awesome-website` with the name of your folder.

### With `uv`

1. Create your site and move into the new folder. [`uvx`][uvx] runs the CLI without installing it permanently:

    ```bash
    uvx --from render-engine-cli render-engine init
    cd my-awesome-website
    ```

2. Install the dependencies listed in the generated `pyproject.toml`:

    ```bash
    uv sync
    ```

!!! Note
    `uv sync` creates a virtual environment in `.venv` and installs everything into it, but doesn't activate it.
    You don't need to: `uv run` always uses the project's `.venv`.

### With `pip`

1. Create a virtual environment and activate it. This keeps your site's packages separate from
   other Python projects:

    ```bash
    python -m venv .venv
    source .venv/bin/activate  # on Windows: .venv\Scripts\activate
    ```

2. Install the CLI. It also installs Render Engine itself:

    ```bash
    pip install render-engine-cli
    ```

3. Create your site and move into the new folder:

    ```bash
    render-engine init
    cd my-awesome-website
    ```

### Answer the `init` questions

Press Enter to accept the default shown in brackets.

| Question | Default | What it does |
| --- | --- | --- |
| Site title | `Untitled Site` | Shown on your site's pages. |
| Site URL | `https://example.com` | Your site's address, used in links, RSS feeds and the sitemap. You can change it later in your app file. |
| Project folder name | based on the title | Name of the root folder for your site. |
| App file name | `app.py` | The Python file that defines your site. |
| Name of the Site variable in the app file | `app` | The name of the `Site` object in your app file. If you're not sure, keep the default. |
| Folder for the built site | `output` | Folder where the built HTML files are written. |
| Include an example collection? | `y` | Answer `n` to create the site without an example collection of pages. |
| Include an example blog? | `y` | Answer `n` to create the site without a blog. |
| Use the Render Engine CLI? | `y` | Adds the CLI to your site's dependencies, so you can use commands like `render-engine serve`. |

To see the options for `init`, such as skipping the questions, run `render-engine init --help`.

## Build and preview your site

The commands below use `uv run`. If you're using pip, run them without the `uv run` prefix,
with your virtual environment activated.

Build your site and serve it at `http://localhost:8000` (the console shows the link):

```bash
uv run render-engine serve # uv
render-engine serve # pip
```

To only build the site, without serving it:

```bash
uv run render-engine build # uv
render-engine build # pip
```
<!-- markdownlint-disable MD046 -->
!!! warning "Old pages stay in the output folder"
    Render Engine doesn't delete old files when it builds your site. If you rename or delete a page, or change its
    `slug`, the old page stays in `output` and still opens in your browser.

    Add `--clean` to `serve` or `build` to empty the folder first. This deletes everything in `output`, so don't keep
    your own files there.
<!-- markdownlint-enable MD046 -->

While you're working on your site, add `--reload` as well. It rebuilds the site every time you change something in
`content/`, `templates/` or `static/`.

### Without the CLI

You can also build the site by running your app file:

```bash
uv run python app.py # uv
python app.py # pip
```

To preview it, serve the output folder and open `http://localhost:8000` in your browser:

```bash
uv run python -m http.server --bind 127.0.0.1 -d output # uv
python -m http.server --bind 127.0.0.1 -d output # pip
```

There's no automatic rebuilding here: run the build command again after each change.

## Check the configuration

The CLI uses the `[tool.render-engine.cli]` section of the generated `pyproject.toml` to find your site:

```toml
[tool.render-engine.cli]
site = "app"
module = "app"
collection = "blog"
```

- `site`: the name of the `Site` object in your app file
- `module`: the name of your app file, without `.py`
- `collection`: the default collection for `render-engine new-entry`

`init` fills this in for you. If you rename your app file or the objects inside it, update this section to match.

## Install Render Engine without a template

If you'd rather write your `app.py` yourself, you only need Render Engine. In your own project, run one of these:

```bash
uv add render-engine        # uv
pip install render-engine   # pip
```

## Additional modules

Render Engine also supports additional parsers and modules, which you install separately.

For example, to use the RSS parser, install the [render-engine-rss] module:

```bash
uv add render-engine-rss        # uv
pip install render-engine-rss   # pip
```

### Continue to [Simple Site Layout]

[ms-store]: https://apps.microsoft.com/detail/9NQ7512CXL7T
[python.org]: https://python.org
[render-engine-cli]: https://pypi.org/project/render-engine-cli/
[render-engine-rss]: https://pypi.org/project/render-engine-rss/
[simple site layout]: layout.md
[uvx]: https://docs.astral.sh/uv/guides/tools/
