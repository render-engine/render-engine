import logging
import re
from pathlib import Path
from typing import Any, cast

from jinja2 import Environment, Template

from render_engine.themes import ThemeManager

from ._base_object import BaseObject
from .parsers import BasePageParser

logger = logging.getLogger("Page")


class BasePage(BaseObject):
    """
    This is the Base Page object.

    It was created to allow for the creation of custom page objects.

    This is not intended to be used directly.

    Attributes:
        slug (str): The slug of the page. Defaults to the `title` slugified.
        content: The content to be rendered by the page.
        parser: The Parser used to parse the page's content. Defaults to `BasePageParser`.
        reference: The attribute to use as the reference for the page in the site's route list.
            Defaults to `slug`.
        extension (str): The file extension for the page. Defaults to ".html".
        routes (list[str] | Path): The list of routes for the page. Defaults to ["./"].
        template (str | Template | None): The template to use for rendering the page.
        site: The Site object that owns the page.
        no_prerender: Flag to not prerender the content
    """

    extension: str = ".html"
    routes: list[str | Path] = ["./"]
    template: str | Template | None
    rendered_content: str | None
    _reference: str = "_slug"
    no_prerender: bool = False
    collection: dict | None = None
    slug_only_url: bool | None = None

    @property
    def _content(self) -> Any:
        """returns the content of the page."""
        return getattr(self, "content", None)

    @property
    def _data(self) -> Any:
        """returns the content of the page."""
        return getattr(self, "data", None)

    def url_for(self) -> str:
        """
        Returns the URL for the page including the first route.

        This gets the relative URL for a page.

        !!! note

            Pages don't have access to the `Site` attrs.
            You cannot get an abolute URL from a Page object.
            Use {{SITE_URL}} in your templates to get the absolute URL.


        This is the preferred way to reference a page inside of a template.
        """
        if (route := self.routes[0]) == "./":
            return f"/{self.path_name}"
        else:
            return f"/{route}" if self.slug_only_url else f"/{route}/{self.path_name}"

    def _render_from_template(self, template: Template, **kwargs) -> str:
        """
        Renders the page from a template.

        If the content looks like a template that

        :param template: Template to render
        :param **kwargs: Data to pass into the template for rendering.
        :return: The rendered page
        """

        template_data = {"data": self._data, "content": self._content}
        if site := getattr(self, "site", None):
            template_data["site_map"] = site.site_map

        if not self.no_prerender and isinstance(self._content, str) and re.search(r"{{.*?site_map.*?}}", self._content):
            # If the content looks like a template, try to render it.
            try:
                content_template = Template(self._content)
            except Exception:
                logger.info(f"Failed to parse {repr(self.path_name)} as a template.", exc_info=True)
            else:
                try:
                    template_data["content"] = content_template.render(
                        **{
                            **self.to_dict(),
                            **template_data,
                            **kwargs,
                        }
                    )
                except Exception:
                    logger.info(f"Failed to pre-render {repr(self.path_name)}.", exc_info=True)

        return template.render(
            **{
                **self.to_dict(),
                **template_data,
                **kwargs,
            },
        )

    def _render_content(self, engine: Environment | None = None, **kwargs) -> str:
        """
        Renders the content of the page.

        If there is not content or a template attribute, an error will be raised.
        """
        engine = getattr(self, "engine", engine)
        template = getattr(self, "template", None)

        # Parsing with a template
        if template and engine:
            template = engine.get_template(template)
            return self._render_from_template(template, **kwargs)

        # Parsing without a template
        try:
            if isinstance(self._content, str):
                return self._content

            else:
                raise ValueError(
                    f"Error rendering {self}. \
                                 The returned content attribute must be a string. Got {type(self._content)}"
                )

        except AttributeError:
            raise AttributeError(
                f"{self} does not have a content attribute. You must either provide a template or content."
            )

    def __str__(self):
        return self._slug

    def __repr__(self) -> str:
        return f"<Page: {self._title}>"

    def render(self, theme_manager: ThemeManager) -> int:
        """Render the page to the file system"""
        rc = 0
        from .site import Site

        site: Site = cast(Site, self.site)

        try:
            for route in self.routes:
                path = Path(site.output_path) / Path(route) / Path(self.path_name)
                path.parent.mkdir(parents=True, exist_ok=True)
                settings = dict()
                if (pm := getattr(self, "plugin_manager", None)) and pm is not None:
                    settings = {**site.plugin_manager.plugin_settings, "route": route}
                    pm.hook.render_content(page=self, settings=settings, site=self.site)
                self.rendered_content = self._render_content(theme_manager.engine)
                # pass the route to the plugin settings
                if pm is not None:
                    pm.hook.post_render_content(page=self.__class__, settings=settings, site=self.site)

                rc += path.write_text(self.rendered_content, encoding="utf-8")
        except Exception as e:
            e.add_note(f"{type(e).__name__} while rendering {self._slug!r}")
            raise
        return rc


class Page(BasePage):
    """
    The general BasePage object used to make web pages.

    Pages can be rendered directly from a template or generated from a file.

    !!! note

        Not all attributes are defined by default (those that are marked *optional*) but
        will be checked for in other areas of the code.

    When you create a page, you specify variables passed into rendering template.

    Attributes:
        content_path:
            The path to the file that will be used to generate the Page's `content`.
        extension: The suffix to use for the page. Defaults to `.html`.
        engine:
            If present, the engine to use for rendering the page.

            !!! note
                **This is normally not set and the `Site`'s engine will be used.**

        reference:
            Used to determine how to reference the page in the `Site`'s route_list.
            Defaults to `slug`.
        routes: The routes to use for the page. Defaults to `["./"]`.
        template:
            The template used to render the page.
            If not provided, the `Site`'s `content` will be used.
        Parser:
            The parser to generate the page's `raw_content`.
            Defaults to `BasePageParser`.
        title: The title of the page. Defaults to the class name.

    """

    content: Any
    content_path: Path | str | None
    inherit_plugins: bool
    parser_extras: dict[str, Any] | None
    title: str
    Parser: type[BasePageParser] = BasePageParser

    def __init__(
        self,
        content_path: Path | str | None = None,
        content: Any | None = None,
        Parser: type[BasePageParser] | None = None,
    ) -> None:
        """
        Initializes a new Page object.

        Args:
            content_path (Path, str, optional): The path to the file that will be used to generate the Page's `content`.
            content (Any, optional): The content of the page.
            Parser (type[BasePageParser], optional): The parser to generate the page's `raw_content`.
                Defaults to `BasePageParser`.
        """
        if Parser:
            self.Parser = cast(type[BasePageParser], Parser)

        # Parse Content from the Content Path or the Content
        if content_path := (content_path or getattr(self, "content_path", None)):
            self.metadata, self.content = self.Parser.parse_content_path(content_path)

        elif content := (content or getattr(self, "content", None)):
            self.metadata, self.content = self.Parser.parse_content(content)

        else:
            self.metadata = {}
            self.content = ""

        # Set the attributes
        for key, val in self.metadata.items():
            setattr(self, key.lower(), val)

        self.content_path = content_path

    @property
    def _content(self) -> Any:
        """
        Returns the parsed content of the page.

        Returns:
            Any: The parsed content of the page.
        """
        content = getattr(self, "content", None)
        if content:
            return self.Parser.parse(content, extras=getattr(self, "parser_extras", {}))
        return content


class RedirectPage(Page):
    redirect_url: str
    redirect_timeout: int = 0
    template = "redirect.html"
    title = "Redirecting..."

    def __init__(self, *args, redirect_url: str = "", **kwargs):
        # Ensure we have a URL to redirect to.
        if redirect_url:
            self.redirect_url = redirect_url
        elif not getattr(self, "redirect_url", None):
            raise RuntimeError("redirect_url must be set")

        if path_name := kwargs.pop("path_name", None):
            self._path_name = path_name

        super().__init__(*args, **kwargs)

        # If we don't have any content defined, use a default.
        if not self.content:
            self.content = f'Redirecting to "{self.redirect_url}" in {self.redirect_timeout} seconds.'

        # Make sure the template will have access to the timeout and URL
        self.template_vars = getattr(self, "template_vars", {})
        self.template_vars["redirect_url"] = self.redirect_url
        self.template_vars["redirect_timeout"] = self.redirect_timeout
