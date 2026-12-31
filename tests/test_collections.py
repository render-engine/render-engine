import datetime as dt
import pathlib
import random
import textwrap

import pluggy
import pytest

from render_engine.collection import Collection
from render_engine.page import Page
from render_engine.parsers import BasePageParser
from render_engine.site import Site
from render_engine.themes import ThemeManager

pm = pluggy.PluginManager("fake_test")


def test_collection_information_parser_passes_to_page(tmp_path):
    """
    Tests that information page parser is passed into the page
    """

    class SimpleBasePageParser(BasePageParser):
        pass

    class BasicCollection(Collection):
        Parser = SimpleBasePageParser
        content_type = Page

    collection = BasicCollection()
    page = collection.get_page()
    assert page.Parser == SimpleBasePageParser


def test_pages_generate_from_collection_content_path(tmp_path: pathlib.Path):
    """
    Tests that pages are generated from a collection
    """

    dir = tmp_path / "content"
    dir.mkdir()

    content = ["foo", "bar", "biz", "baz"]
    for count, val in enumerate(content):
        dir.joinpath(f"test{count}.md").write_text(val, encoding="utf-8")

    class BasicCollection(Collection):
        content_path = dir

    collection = BasicCollection()
    assert len([page for page in collection]) == len(content)

    for page in collection:
        # Order is not guaranteed
        assert page.content in content


def test_collection_archive_no_items_per_page(caplog, tmp_path: pathlib.Path):
    """
    Tests that archive generates a single page if items_per_page is not set
    """

    tmp_dir = tmp_path / "content"
    tmp_dir.mkdir()
    file = tmp_dir / "test.md"
    file.write_text("test", encoding="utf-8")

    class BasicCollection(Collection):
        content_path = tmp_dir.absolute()

    with caplog.at_level("WARNING"):
        collection = BasicCollection()
        assert len(list(collection.archives)) == 1
        assert "`has_archive` is set to `False`" in caplog.text
        assert "BasicCollection" in caplog.text


def test_collection_context(tmp_path: pathlib.Path):
    """
    Tests that `collection` context is passed to the page objects
    """

    tmp_dir = tmp_path / "content"
    tmp_dir.mkdir()
    file = tmp_dir / "test.md"
    file.write_text("test", encoding="utf-8")

    class BasicCollection(Collection):
        content_path = tmp_dir.absolute()
        archive_template = None

    collection = BasicCollection()

    for page in collection:
        assert page.collection["title"] == collection._title


def test_collection_archives_has_title_of_collection(tmp_path: pathlib.Path):
    """
    Tests that the title of the Archive Collection is the same as the parent Collection.

    This should be the case with all archive pages generated

    Issue #105
    """
    tmp_dir = tmp_path / "content"
    tmp_dir.mkdir()

    file1 = tmp_dir / "test.md"
    file1.write_text("test1", encoding="utf-8")

    file2 = tmp_dir / "test2.md"
    file2.write_text("test", encoding="utf-8")

    class BasicCollection(Collection):
        content_path = tmp_dir.absolute()
        items_per_page = 1

    collection = BasicCollection()
    assert len(list(collection.archives)) == 3
    for archive in collection.archives:
        assert archive._title == collection._title


def test_collection_archives_has_template_vars(tmp_path: pathlib.Path):
    """
    Tests that all attributes of a Collection are available in the template_vars of
    an Archive

    issue #1316
    """
    tmp_dir = tmp_path / "content"
    tmp_dir.mkdir()
    file = tmp_dir / "test.md"
    file.write_text("test", encoding="utf-8")

    class BasicCollection(Collection):
        content_path = tmp_dir.absolute()
        archive_template = None
        test_attribute = "test"

    collection = BasicCollection()

    for archive in collection.archives:
        assert archive.template_vars["test_attribute"] == "test"


def test_collection_paginated_archives_start_at_1(tmp_path: pathlib.Path):
    """Tests that the first archive page is page 1 and not page 0"""

    tmp_dir = tmp_path / "content"
    tmp_dir.mkdir()

    file1 = tmp_dir / "test.md"
    file1.write_text("test1", encoding="utf-8")

    file2 = tmp_dir / "test2.md"
    file2.write_text("test", encoding="utf-8")


@pytest.mark.parametrize(
    "attr,attrval",
    [
        ("template", "test.html"),
        ("routes", ["/test/long/route"]),
    ],
)
def test_collection_attrs_pass_to_page(tmp_path, attr: str, attrval: str | list[str]):
    """Tests that the template attribute for the collection is passed to the page"""

    class SimpleBasePageParser(BasePageParser):
        pass

    class BasicCollection(Collection):
        PageParser = SimpleBasePageParser
        content_type = Page

    setattr(BasicCollection, attr, attrval)

    collection = BasicCollection()
    page = collection.get_page()

    assert getattr(page, attr) == attrval


def test_collection_sort_by__title():
    """
    Tests that collections are sorted by their `_title`
    """

    class PageA(Page):
        title = "Page A"
        content = "This Page should list first"

    class PageB(Page):
        title = "Page B"
        content = "This Page should list second"

    class PageC(Page):
        title = "Page C"
        content = "This Page should list third"

    # Create instances of the page classes
    page_a = PageA()
    page_b = PageB()
    page_c = PageC()

    # Expected sorted order
    expected_pages = [page_a, page_b, page_c]

    # Create a mixed order of pages to test sorting
    mixed_pages = [page_c, page_a, page_b]

    class CustomCollection(Collection):
        pages = mixed_pages

    custom_collection = CustomCollection()
    sorted_pages = list(custom_collection.sorted_pages)

    # Verify the sorted order matches expected order by checking titles
    assert [page.title for page in sorted_pages] == [page.title for page in expected_pages]


def test_collection_custom_sort_by():
    """
    Tests that the sort_by can be changed
    """

    class PageA(Page):
        title = "Page A"
        content = "This Page should list first"
        custom_sort_content = "z"

    class PageB(Page):
        title = "Page B"
        content = "This Page should list second"
        custom_sort_content = "4"

    class PageC(Page):
        title = "Page C"
        content = "This Page should list third"
        custom_sort_content = "b"

    # Create instances of the page classes
    page_a = PageA()
    page_b = PageB()
    page_c = PageC()

    # Expected order based on custom_sort_content: 4, b, z
    expected_pages = [page_b, page_c, page_a]

    # Create a mixed order of pages
    mixed_pages = [page_a, page_c, page_b]

    class CustomCollection(Collection):
        sort_by = "custom_sort_content"
        pages = mixed_pages

    custom_collection = CustomCollection()
    sorted_pages = list(custom_collection.sorted_pages)

    # Verify the sorted order by checking custom_sort_content values
    assert [page.custom_sort_content for page in sorted_pages] == [page.custom_sort_content for page in expected_pages]


def test_collection_sort_by_error_missing():
    """
    Tests that a custom error message is raised when pages are missing
    the attribute specified in sort_by.
    """

    class PageA(Page):
        title = "Page A"
        content = "This Page is fine"
        custom_sort_content = "z"

    class PageB(Page):
        title = "Page B"
        content = "This Page should error because it is missing the sort_by"

    # Create instances of the page classes
    page_a = PageA()
    page_b = PageB()

    class SortByErrorCollection(Collection):
        sort_by = "custom_sort_content"
        pages = [page_b, page_a]

    custom_collection = SortByErrorCollection()

    with pytest.raises(AttributeError) as excinfo:
        custom_collection.sorted_pages

    # Check that the error message contains helpful information
    assert "Cannot sort pages" in str(excinfo.value)
    assert "custom_sort_content" in str(excinfo.value)
    assert "SortByErrorCollection" in str(excinfo.value)


def test_collection_custom_sort_by_list():
    """
    Tests that the sort_by can be changed
    """

    class PageA(Page):
        title = "Page A"
        content = "This Page should list first"
        custom_sort_content = "z"
        other_sort_content = 1

    class PageB(Page):
        title = "Page B"
        content = "This Page should list second"
        custom_sort_content = "4"
        other_sort_content = 1

    class PageC(Page):
        title = "Page C"
        content = "This Page should list third"
        custom_sort_content = "b"
        other_sort_content = 1

    # Create instances of the page classes
    page_a = PageA()
    page_b = PageB()
    page_c = PageC()

    # Expected order based on custom_sort_content: 4, b, z
    expected_pages = [page_b, page_c, page_a]

    # Create a mixed order of pages
    mixed_pages = [page_a, page_c, page_b]

    class CustomCollection(Collection):
        sort_by = ["other_sort_content", "custom_sort_content"]
        pages = mixed_pages

    custom_collection = CustomCollection()
    sorted_pages = list(custom_collection.sorted_pages)

    # Verify the sorted order by checking custom_sort_content values
    assert [page.custom_sort_content for page in sorted_pages] == [page.custom_sort_content for page in expected_pages]


def test_collection_custom_sort_by_list_with_date():
    """
    Tests that the sort_by can be changed
    """

    class PageA(Page):
        title = "Page A"
        content = "This Page should list first"
        custom_sort_content = "z"
        other_sort_content = 1
        date = "2025-06-01"

    class PageB(Page):
        title = "Page B"
        content = "This Page should list second"
        custom_sort_content = "4"
        date = "2025-06-01"
        other_sort_content = 1

    class PageC(Page):
        title = "Page C"
        content = "This Page should list third"
        custom_sort_content = "b"
        other_sort_content = 1
        date = "2025-06-02"

    # Create instances of the page classes
    page_a = PageA()
    page_b = PageB()
    page_c = PageC()

    # Expected order based on custom_sort_content: 4, b, z
    expected_pages = [page_b, page_a, page_c]

    # Create a mixed order of pages
    mixed_pages = [page_a, page_c, page_b]

    class CustomCollection(Collection):
        sort_by = ["other_sort_content", "date", "custom_sort_content"]
        pages = mixed_pages

    custom_collection = CustomCollection()
    sorted_pages = list(custom_collection.sorted_pages)

    # Verify the sorted order by checking custom_sort_content values
    assert [page.custom_sort_content for page in sorted_pages] == [page.custom_sort_content for page in expected_pages]


def test_collection_sort_by_date():
    """
    Tests that sorting by date works.
    """
    dt_entry = dt.datetime(year=2026, month=11, day=9, hour=16, minute=3)
    date_entry = (dt_entry - dt.timedelta(days=1)).date()
    test_dates = [(dt_entry - dt.timedelta(days=3)).date(), dt_entry - dt.timedelta(days=2), date_entry, dt_entry]

    expected: list[Page] = []
    shuffled: list[Page] = []
    for idx, date in enumerate(test_dates):
        page = Page(content=f"Page {idx} {date=}")
        page.date = date
        expected.append(page)
        shuffled.append(page)

    # Ensure that we don't get the same order when shuffling.
    while shuffled == expected:
        random.shuffle(shuffled)

    class CustomCollection(Collection):
        sort_by: str = "date"
        pages: list[Page] = shuffled

    assert [page.date for page in CustomCollection().sorted_pages] == test_dates


@pytest.mark.parametrize(
    "content, context, expected",
    [
        (
            "",
            {"title": "title"},
            textwrap.dedent(
                """---
title: title
---

Hello, world!"""
            ),
        ),
        (
            "test",
            {},
            textwrap.dedent(
                """---
title: Untitled Entry
---

test"""
            ),
        ),
        (
            "",
            {},
            textwrap.dedent(
                """---
title: Untitled Entry
---

Hello, world!"""
            ),
        ),
    ],
)
def test_create_entry(tmp_path: pathlib.Path, content, context, expected):
    """Test the create_entry method"""
    tmp_dir = tmp_path / "content"
    tmp_dir.mkdir()

    class BasicCollection(Collection):
        content_path = tmp_dir.absolute()

    filename = "test.md"
    filepath = tmp_dir / filename
    assert str(filepath) in BasicCollection().create_entry(
        filepath=filepath, editor=None, content=content, metadata=context
    )
    assert filepath.read_text(encoding="utf-8").strip() == expected


def test_create_entry_no_filename():
    """Test create_entry with no filename raises an exception"""
    # Since the base Collection object uses a FileContentManager
    with pytest.raises(ValueError):
        Collection().create_entry()


def test_collection_exception_groups(tmp_path: pathlib.Path):
    """Test that collection.render will raise an ExceptionGroup if one or more pages in it raises an exception"""
    tmp_dir: pathlib.Path = tmp_path / "output"

    class ExceptionPage(Page):
        def __init__(self, title):
            super().__init__()
            self.title = title

        def render(self, theme_manager: ThemeManager) -> int:
            raise RuntimeError("Failed to render")

    class GoodPage(Page):
        title = "Good Page"
        content = "Good page"

    site = Site()
    site.output_path = tmp_dir

    @site.collection
    class TestCollection(Collection):
        pages = [ExceptionPage(title=f"exception page {count}") for count in range(2)] + [GoodPage()]

    TestCollection.site = site

    with pytest.raises(ExceptionGroup) as eg:
        TestCollection.render()
    assert len(eg.value.exceptions) == 2
    assert (site.output_path / "good-page.html").exists()
