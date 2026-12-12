from collections.abc import Iterable
from pathlib import Path
from typing import Any

from jinja2 import Template

from render_engine.plugins import PluginManager

from .page import BasePage, RedirectPage


class Archive(BasePage):
    """
    The Archive is a Page object used by the collection that focuses on presenting the Collection's pages.

    Attributes:
        pages (list[BasePage]): The list of pages to include in the archive.
        title (str): The title of the archive.
        template_vars (dict[str, Any]): The template variables to use for rendering the archive.
        routes (list[str | Path]): The routes for where the archive page should be generated.
        archive_index (int, optional): The index of the page in the series of archive pages. Defaults to 0.
        is_index (bool, optional): Indicates whether the archive is the index page. Defaults to False.
        plugin_manager (PluginManager | None, optional): The plugin manager for the archive. Defaults to None.
        template (str | Template, optional): The template to use for rendering the archive.
            Defaults to "archive.html".

    !!! Warning "Not Directly Used"
        The Archive object is not meant to be used directly.
        It is used by the [Collection][src.render_engine.Collection] object.
        Attributes can be used to customize.
    """

    def __init__(
        self,
        title: str,
        pages: Iterable[BasePage],
        template_vars: dict[str, Any],
        routes: list[str | Path],
        archive_index: int = 0,
        is_index: bool = False,
        plugin_manager: PluginManager | None = None,
        template: str | Template | None = "archive.html",
    ) -> None:
        super().__init__()
        self.slug = title
        self.title = title
        self.archive_index = archive_index
        self.is_index = is_index

        if archive_index:
            self.slug = f"{self._slug}{archive_index}"
        self.pages = pages
        self.plugin_manager = plugin_manager
        self.routes = routes
        self.template = template
        self.template_vars = template_vars

    def _use_slug_only_url(self) -> bool:
        value = getattr(self, "slug_only_url", None)
        if value is None:
            site = getattr(self, "site", None)
            value = getattr(site, "slug_only_urls", False)
        return bool(value)

    def render(self, theme_manager) -> int:
        """Render the archive, using a clean URL when slug-only URLs are enabled."""
        if not self.archive_index or not self._use_slug_only_url():
            return super().render(theme_manager)

        route = str(self.routes[0]) if self.routes else "./"
        if route in (".", "./"):
            route_path = ""
        elif route.startswith("./"):
            route_path = route[2:].strip("/")
        else:
            route_path = route.strip("/")

        canonical_route = f"{route_path}/{self._slug}" if route_path else self._slug
        redirect = RedirectPage(
            redirect_url=f"/{canonical_route}",
            path_name=self.path_name,
        )
        redirect.routes = [str(route) for route in self.routes]
        redirect.site = self.site
        redirect.render(theme_manager)

        self.routes = [canonical_route]
        self._path_name = "index.html"

        return super().render(theme_manager)
