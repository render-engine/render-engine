import json
import re
from collections import defaultdict
from pathlib import Path

import pluggy
import pytest
import toml
from jinja2 import DictLoader, Environment, FileSystemLoader
from rich.progress import Progress

from render_engine import DataObject
from render_engine.archive import Archive
from render_engine.collection import Collection
from render_engine.feeds import RSSFeed
from render_engine.page import Page
from render_engine.plugins import SiteSpecs
from render_engine.site import Site
from render_engine.themes import Theme

pm = pluggy.PluginManager("fake_test")


@pytest.fixture
def site(tmp_path: Path):
    _site = Site()
    _site.output_path = tmp_path / "output"
    _site.static_paths.add(tmp_path / "static")
    return _site


def test_site_defaults(site):
    """
    Tests that a site can be created with default variables.
    Those values are:
        - SITE_TITLE: "Untitled Site"
        - SITE_URL: "http://example.com"
    """

    assert site.site_vars["SITE_TITLE"] == "Untitled Site"
    assert site.site_vars["SITE_URL"] == "http://localhost:8000/"


def test_site_site_vars_override_defaults_via_class():
    """
    Tests that a site can be created with default variables.
    """

    site_vars = {
        "SITE_TITLE": "My Site",
        "SITE_URL": "https://my-site.com",
    }

    site.site_vars = site_vars

    assert site.site_vars["SITE_TITLE"] == "My Site"
    assert site.site_vars["SITE_URL"] == "https://my-site.com"


def test_site_page_in_route_list(site, tmp_path: Path):
    tmp_dir = tmp_path / "content"
    tmp_dir.mkdir()
    file = tmp_dir / "test.md"
    file.write_text("test")

    # assert that the route list is empty
    assert len(site.route_list) == 0

    class CustomPage(Page):
        test_value = "test"
        content_path = file.absolute()

    site.page(CustomPage)

    assert site.route_list["custompage"].test_value == "test"


def test_site_collection_in_route_list(site):
    """Tests that when a collection is added to the route_list it is only the colleciton"""
    # assert that the route list is empty
    assert len(site.route_list) == 0

    class CustomPage1(Page):
        pass

    class CustomPage2(Page):
        pass

    class collection(Collection):
        pages = [CustomPage1(), CustomPage2()]

    collection = site.collection(collection)

    assert site.route_list["collection"] == collection
    assert len(site.route_list) == 1
    assert "custompage1" in [getattr(page, page._reference) for page in site.route_list["collection"]]


def test_site_page_with_multiple_routes_has_one_entry_in_routes_list(site):
    """Tests a page with multiple routes only has one entry in the routes list"""

    class CustomPage(Page):
        test_value = "test"
        routes = ["customroute", "customroute2"]

    site.page(CustomPage)

    assert len(site.route_list) == 1


def test_url_for_Page_in_site(site, tmp_path: Path):
    """Tests that url_for a page is added to a template"""
    test_template = Path(tmp_path / "template.html")
    test_template.write_text("The URL is '{{ 'custompage'|url_for }}'")
    site.theme_manager.engine.loader.loaders.insert(0, FileSystemLoader(tmp_path))

    @site.page
    class CustomPage(Page):
        template = test_template.name

    site.render()
    custom_page = site.output_path / "custompage.html"
    assert custom_page.exists()
    assert custom_page.read_text() == "The URL is '/custompage.html'"


def test_collection_archive_in_route_list(site, tmp_path: Path):
    """Given a collection with an archive, the archive should be in the route list and accessible with url_for"""
    test_collection_archive_template = Path(tmp_path / "archive_template.html")
    test_collection_archive_template.write_text("This is the collection archive")

    test_collection_template = Path(tmp_path / "collection_archive_item_template.html")
    test_collection_template.write_text("The collection archive route is at '{{ 'customcollection' |url_for }}'")

    site.theme_manager.engine.loader.loaders.insert(0, FileSystemLoader(tmp_path))

    class CustomCollectionPage(Page):
        template = test_collection_template.name

    @site.collection
    class CustomCollection(Collection):
        archive_template = test_collection_archive_template.name
        has_archive = True
        pages = [CustomCollectionPage()]

    site.render()
    assert site.output_path.joinpath("customcollection.html").exists()
    assert site.output_path.joinpath("customcollectionpage.html").exists()
    assert site.output_path.joinpath("customcollection.html").read_text() == "This is the collection archive"
    assert (
        site.output_path.joinpath("customcollectionpage.html").read_text()
        == "The collection archive route is at '/customcollection.html'"
    )


@pytest.fixture(scope="module")
def site_with_collection(tmp_path_factory: pytest.TempPathFactory):
    collection_archive_path = tmp_path_factory.getbasetemp() / "collection_archive_items"
    collection_archive_output_path = collection_archive_path / "output"
    static_tmp_dir = collection_archive_path / "static"
    static_tmp_dir.mkdir(parents=True)
    Path(static_tmp_dir / Path("test.txt")).write_text("test")

    _site = Site()
    _site.output_path = collection_archive_output_path
    _site.static_paths.add(static_tmp_dir)

    class CustomCollectionPages1(Page):
        content = "test"

    class CustomCollectionPages2(Page):
        content = "test"

    @_site.collection
    class CustomPagesCollection(Collection):
        has_archive = True
        pages = [CustomCollectionPages1(), CustomCollectionPages2()]
        items_per_page = 1

    _site.render()
    yield _site


def test_collection_archives_generates_by_items_per_page(site_with_collection: Site):
    """
    Archive pages should be created using the items_per_page value

    Example:
        If items_per_page is 1, and there are 2 pages then there should be 3 archive pages.
        0: all page items
        1: first page item
        2: second page item
    """

    assert len(list(site_with_collection.route_list["custompagescollection"].archives)) == 3


def test_collection_archive_pages_in_route_list(site_with_collection: Site):
    """Given a collection with an archive, the archive should be in the route list and accessible with url_for"""

    for page in site_with_collection.route_list["custompagescollection"].archives:
        assert Path(site_with_collection.output_path / page.path_name).exists()


def test_collection_propagates_slug_only_urls(site: Site):
    """Validate that slug_only_url propagates from Site --> Collection"""
    site.slug_only_urls = True

    class CustomCollectionPages1(Page):
        content = "test"

    class CustomCollectionPages2(Page):
        content = "test"

    @site.collection
    class CustomPagesCollection(Collection):
        has_archive = True
        pages = [CustomCollectionPages1(), CustomCollectionPages2()]
        items_per_page = 1

    assert CustomPagesCollection.slug_only_url is True
    site.render()
    coll_slug = CustomPagesCollection.slug
    collection: Collection = site.route_list[coll_slug]
    for entry in collection.all_content:
        slug = getattr(entry, "slug", entry._slug)
        match entry:
            case RSSFeed():
                # RSSFeed should ignore the slug_only_url
                assert Path(site.output_path, entry.path_name).exists()
            case Archive():
                if entry.is_index:
                    # Archive index should create both `index.html` and `{collection.slug}.html`
                    assert Path(site.output_path, "index.html").exists()
                    assert Path(site.output_path, f"{coll_slug}.html").exists()
                else:
                    # Archive that isn't an index should create `slug.html` and `slug/index.html`
                    assert Path(site.output_path, f"{slug}.html").exists()
                    assert Path(site.output_path, coll_slug, slug, "index.html").exists()
            case _:
                # Anything else should create `slug.html` and `slug/index.html`
                assert Path(site.output_path, f"{slug}.html").exists()
                assert Path(site.output_path, coll_slug, slug, "index.html").exists()


def test_collection_overrides_site_on_slug_only_url(site):
    site.slug_only_url = True

    @site.collection
    class TestCollection(Collection):
        slug_only_url = False

    assert site.slug_only_url is True
    assert site.route_list["testcollection"].slug_only_url is False


def test_url_for_Collection_in_site(site: Site, tmp_path: Path):
    """
    Tests that url_for a page in a collection is added to a template
    """
    test_template = Path(tmp_path / "custom_template.html")
    test_template.write_text("The URL is '{{ 'customcollection.customcollectionpage' | url_for }}'")
    if site.theme_manager.engine.loader is not None:
        site.theme_manager.engine.loader.loaders.insert(0, FileSystemLoader(tmp_path))

    class CustomCollectionPage(Page):
        template = test_template.name

    @site.collection
    class CustomCollection(Collection):
        template = test_template.name
        pages = [CustomCollectionPage()]

    site.render()
    custom_page = site.output_path / "customcollectionpage.html"
    assert custom_page.exists()
    assert custom_page.read_text() == "The URL is '/customcollectionpage.html'"


def test_site_output_path(site, tmp_path: Path):
    """Tests site outputs to output_path"""

    @site.page
    class CustomPage(Page):
        content = "this is a test"

    site.render()

    assert (site.output_path / "custompage.html").exists()


def test_site_static_renders_in_static_output_path(site_with_collection: Site):
    """
    Tests that a static file is rendered in the static output path.
    """

    assert Path(site_with_collection.output_path, "static", "test.txt").exists()


def tests_site_nested_static_paths(tmp_path: Path, site: Site):
    """given a static path with nested directories, the output should be the same"""
    static_tmp_dir = tmp_path / "static"
    output_tmp_dir = tmp_path / "output"
    output_tmp_dir.mkdir()
    static_tmp_dir.mkdir()
    Path(static_tmp_dir / "nested").mkdir()
    Path(static_tmp_dir / "nested" / Path("test.txt")).write_text("test")
    Path(static_tmp_dir / Path("test.txt")).write_text("test")

    site.output_path = output_tmp_dir
    site.static_paths.add(static_tmp_dir)
    site.render()
    assert (output_tmp_dir / "static" / "test.txt").exists()
    assert (output_tmp_dir / "static" / "nested" / "test.txt").exists()


def tests_site_multiple_static_paths(tmp_path: Path, site: Site):
    """given a static path with nested directories, the output should be the same"""
    static_tmp_dir = tmp_path / "static"
    output_tmp_dir = tmp_path / "output"
    output_tmp_dir.mkdir()
    static_tmp_dir.mkdir()
    Path(static_tmp_dir / Path("test.txt")).write_text("test")

    second_static_tmp_dir = tmp_path / "static2"
    second_static_tmp_dir.mkdir()
    Path(second_static_tmp_dir / Path("test2.txt")).write_text("test")

    site.output_path = output_tmp_dir
    site.static_paths.update([static_tmp_dir, second_static_tmp_dir])
    site.render()
    assert (output_tmp_dir / "static" / "test.txt").exists()
    assert (output_tmp_dir / "static2" / "test2.txt").exists()


def test_site_nonexistent_static_path(tmp_path: Path, site: Site):
    """Rendering should succeed when a static path does not exist."""
    missing_static_dir = tmp_path / "nonexistent_static"
    site.static_paths.add(missing_static_dir)
    assert missing_static_dir.exists() is False
    site.render()


def test_site_theme_update_settings(site, tmp_path: Path):
    """Tests that the theme manager updates the settings"""
    site = Site()

    assert "theme" in site.site_vars
    assert "test" not in site.site_vars
    site.update_theme_settings(test="test")
    assert site.site_vars["theme"]["test"] == "test"


def test_plugin_in_theme_added_to_plugins(site):
    """Tests that a plugin added to a theme is added to the site"""

    class plugin(SiteSpecs):
        pass

    class theme(Theme):
        loader = DictLoader({"test.html": "test"})
        prefix = "test"
        plugins = [plugin]
        filters = []

    site.register_theme(
        theme,
    )
    assert plugin in site.plugin_manager.plugins


def test_collection_archive_0_is_index(site, tmp_path: Path):
    test_collection_archive = Path(tmp_path / "archive_template")
    site.output_path = test_collection_archive

    class CustomCollectionPage(Page):
        content = "Test"

    @site.collection
    class CustomCollection(Collection):
        routes = ["test"]
        has_archive = True
        pages = [CustomCollectionPage()]

    site.render()
    assert Path(test_collection_archive / "test" / "index.html").exists()


def test_custom_template_path_assignment(site, tmp_path):
    """
    asserts that you can assign a new template path to an initialized site

    Template paths are used to find templates when rendering pages.

    The attribute is saved in the template_manager's ChoiceLoader.
    """

    test_custom_template_path = Path(tmp_path / "custom_template_path")
    test_custom_template_path.mkdir()
    test_custom_template = test_custom_template_path / "test_custom_template.html"
    test_custom_template.touch()
    site = Site()
    site.template_path = str(test_custom_template_path)
    assert site.theme_manager.engine.get_template("test_custom_template.html")


@pytest.mark.parametrize(
    "seri_out, seri_in, kwargs",
    [
        (json.dumps, json.loads, None),
        (json.dumps, json.loads, {}),
        (json.dumps, json.loads, {"indent": 2}),
        (toml.dumps, toml.loads, None),
        (None, json.loads, None),
    ],
)
def test_site_with_data_object(tmp_path, seri_in, seri_out, kwargs):
    """Tests that the data object renders properly"""
    site = Site()
    output_path: Path = Path(tmp_path)
    site.output_path = output_path

    source_data: dict = {"key": "value"}
    output_filename = "data_object.json"

    @site.data_object
    class MyDataObject(DataObject):
        data_object = source_data
        path_name = output_filename
        serializer = seri_out

    site.render()
    output_file = (output_path / output_filename).read_text()
    assert seri_in(output_file) == source_data


def test_site_slug_only_url_page(site, tmp_path: Path):
    """Tests site outputs to output_path"""

    @site.page
    class CustomPage(Page):
        content = "this is a test"
        slug_only_url = True

    site.render()

    assert (site.output_path / "custompage.html").exists()
    assert (site.output_path / "custompage/index.html").exists()


def test_site_slug_only_url_site(site, tmp_path: Path):
    """Tests site outputs to output_path"""
    site.slug_only_urls = True

    @site.page
    class CustomPage(Page):
        content = "this is a test"

    site.render()

    assert (site.output_path / "custompage.html").exists()
    assert (site.output_path / "custompage/index.html").exists()


def test_site_slug_only_url_site_false(site, tmp_path: Path):
    """Tests site outputs to output_path"""
    site.slug_only_urls = False

    @site.page
    class CustomPage(Page):
        content = "this is a test"

    site.render()

    assert (site.output_path / "custompage.html").exists()
    assert not (site.output_path / "custompage/index.html").exists()


def test_site_constructor():
    """Tests that variables set via the constructor work"""
    test_kwargs = {
        "output_path": "override",
        "template_path": "override",
        "static_paths": {"override"},
        "plugin_settings": {},
        "render_html_site_map": True,
        "render_xml_site_map": True,
        "slug_only_urls": True,
        "site_vars": {},
    }
    site = Site(**test_kwargs)
    for attr, value in test_kwargs.items():
        assert getattr(site, attr) == value, f"Failure at {attr}"


def test_site_constructor_sub_class():
    """Tests that attributes set when subclassing override the constructor"""
    test_kwargs = {
        "output_path": "override",
        "template_path": "override",
        "static_paths": {"override"},
        "plugin_settings": {},
        "render_html_site_map": True,
        "render_xml_site_map": True,
        "slug_only_urls": True,
        "site_vars": {},
    }

    class TestSite(Site):
        _output_path: str | Path = "output_override"
        _template_path: str | Path = "templates_override"
        _static_paths: set = {"static_override"}
        plugin_settings: dict = {"plugins_override": defaultdict(dict)}
        render_html_site_map: bool = False
        render_xml_site_map: bool = True
        slug_only_urls: bool = False
        site_vars: dict = {"site_vars_override": True}

    site = TestSite(**test_kwargs)
    expected_attrs = {
        "output_path": TestSite._output_path,
        "template_path": TestSite._template_path,
        "static_paths": TestSite._static_paths,
        "plugin_settings": TestSite.plugin_settings,
        "render_html_site_map": TestSite.render_html_site_map,
        "render_xml_site_map": TestSite.render_xml_site_map,
        "slug_only_urls": TestSite.slug_only_urls,
        "site_vars": TestSite.site_vars,
    }

    for attr, value in expected_attrs.items():
        assert getattr(site, attr) == value, f"Failure at {attr}"


def test_static_files_appear_in_site_map_after_render(tmp_path: Path):
    """Static files should be included in site.site_map once the site has been rendered"""
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "logo.png").write_text("fake-image-bytes")

    site = Site()
    site.output_path = tmp_path / "output"
    site.static_paths.add(static_dir)
    site.include_static_in_site_map = True

    @site.page
    class CustomPage(Page):
        content = "this is a test"

    site.render()

    entry = site.site_map.find("/static/logo.png", attr="url_for")
    assert entry is not None
    assert entry.title == "logo.png"


def test_static_files_appear_in_xml_site_map(tmp_path: Path):
    """Rendered site_map.xml should include a <url> entry for static files"""
    static_dir = tmp_path / "static"
    static_dir.mkdir()
    (static_dir / "logo.png").write_text("fake-image-bytes")

    site = Site()
    site.output_path = tmp_path / "output"
    site.static_paths.add(static_dir)
    site.include_static_in_site_map = True
    site.render_xml_site_map = True

    @site.page
    class CustomPage(Page):
        content = "this is a test"

    site.render()

    xml_content = (site.output_path / "site_map.xml").read_text()
    assert "http://localhost:8000/static/logo.png" in xml_content


def test_nested_static_files_appear_in_site_map(tmp_path: Path):
    """Nested static files (subfolders) should also get their own site map entry"""
    static_dir = tmp_path / "static"
    (static_dir / "nested").mkdir(parents=True)
    (static_dir / "nested" / "test.txt").write_text("test")

    site = Site()
    site.output_path = tmp_path / "output"
    site.static_paths.add(static_dir)
    site.include_static_in_site_map = True

    @site.page
    class CustomPage(Page):
        content = "this is a test"

    site.render()

    entry = site.site_map.find("/static/nested/test.txt", attr="url_for")
    assert entry is not None


@pytest.mark.parametrize(
    "raise_on_error, print_errors",
    (
        (True, True),
        (True, False),
        (False, True),
        (False, False),
    ),
)
def test_render_reports_route_errors_without_aborting(site, tmp_path: Path, capsys, raise_on_error, print_errors):
    """Tests that errors during rendering are properly handled"""
    template = tmp_path / "t.html"
    template.write_text("ok")
    site.theme_manager.engine.loader.loaders.insert(0, FileSystemLoader(tmp_path))
    site.raise_on_error = raise_on_error
    site.print_errors = print_errors

    @site.page
    class GoodPage(Page):
        template = "t.html"

    @site.page
    class BadPage(Page):
        template = "t.html"

        def _render_content(self, engine: Environment | None = None, **kwargs):
            raise ValueError("boom")

    if raise_on_error:
        with pytest.raises(RuntimeError):
            site.render()
    else:
        site.render()
    err = capsys.readouterr().err
    if not print_errors:
        assert "badpage" in err.lower()
        assert "ValueError" in err
    match = re.search(r"written to (?P<path>.+\.log)", err)
    assert match, err
    report = Path(match.group("path").strip())
    assert report.exists()
    contents = report.read_text()
    if print_errors:
        assert contents in err
    assert "boom" in contents
    assert "Traceback" in contents
    assert (site.output_path / "goodpage.html").exists()


def test_render_reports_errors_after_progress_bar_stops(site, monkeypatch):
    """Tests that the progress bar has stopped before errors are reported, so it can't erase them"""
    events = []

    class RecordingProgress(Progress):
        def stop(self):
            super().stop()
            events.append("progress stopped")

    def report_render_errors(render_errors):
        events.append("errors reported")
        return "error.log"

    monkeypatch.setattr("render_engine.site.Progress", RecordingProgress)
    monkeypatch.setattr(site, "_report_render_errors", report_render_errors)

    @site.page
    class BadPage(Page):
        def _render_content(self, engine: Environment | None = None, **kwargs):
            raise ValueError("boom")

    site.render()

    assert events == ["progress stopped", "errors reported"]


def test_report_render_errors_keeps_text_unchanged(site, capsys):
    """Tests that square brackets aren't removed and long lines aren't split"""
    site.output_path = site.output_path / ("long_folder_name" * 10)
    site.output_path.mkdir(parents=True)
    note = "ValueError while rendering 'list[str]' " + "long " * 30 + "note"
    error = ValueError("boom")
    error.add_note(note)

    site._report_render_errors([error])

    err = capsys.readouterr().err
    error_file = next(site.output_path.glob("error_*.log"))
    assert note in err
    assert f"written to {error_file}" in err


def test_report_render_errors_uses_color_and_links_to_error_file(site, monkeypatch, capsys):
    """Tests that the error report is colored and the path to the error file is clickable in a terminal"""
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr(
        "rich.console.detect_legacy_windows", lambda: False
    )  # old Windows consoles do not support links

    site.output_path = site.output_path / "folder with spaces"
    site.output_path.mkdir(parents=True)
    error = ValueError("boom")
    error.add_note("ValueError while rendering 'badpage'")

    site._report_render_errors([error])

    err = capsys.readouterr().err
    error_file = next(site.output_path.glob("error_*.log"))
    assert re.search(r"\x1b\[[\d;]+mValueError while rendering", err)
    assert re.search(r"\x1b\[[\d;]+mExceptions found", err)
    assert f"{error_file.resolve().as_uri()}\x1b\\" in err
