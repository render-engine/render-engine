from pathlib import Path

import pytest

from render_engine.collection import Collection
from render_engine.page import Page


class BlogPost(Page):
    content = "Hello from the blog"
    slug = "hello"
    routes = ["blog"]


@pytest.fixture
def slug_site(site, tmp_path):
    site.output_path = tmp_path / "output"
    return site


def test_archive_pages_inherit_site_slug_only_urls(slug_site):
    site = slug_site
    site.slug_only_urls = True

    @site.collection
    class Blog(Collection):
        routes = ["blog"]
        has_archive = True
        items_per_page = 1
        pages = [BlogPost(), BlogPost()]

    site.render()

    output = Path(site.output_path)
    assert (output / "blog" / "index.html").exists()
    assert (output / "blog" / "blog.html").exists()
    assert (output / "blog" / "blog1" / "index.html").exists()
    assert (output / "blog" / "blog1.html").exists()
    assert (output / "blog" / "blog2" / "index.html").exists()
    assert (output / "blog" / "blog2.html").exists()


def test_archive_pages_can_opt_out_of_site_slug_only_urls(slug_site):
    site = slug_site
    site.slug_only_urls = True

    @site.collection
    class Blog(Collection):
        routes = ["blog"]
        slug_only_url = False
        has_archive = True
        items_per_page = 1
        pages = [BlogPost(), BlogPost()]

    site.render()

    output = Path(site.output_path)
    assert (output / "blog" / "blog1.html").exists()
    assert not (output / "blog" / "blog1" / "index.html").exists()


def test_archive_pages_can_opt_in_to_slug_only_urls(slug_site):
    site = slug_site
    site.slug_only_urls = False

    @site.collection
    class Blog(Collection):
        routes = ["blog"]
        slug_only_url = True
        has_archive = True
        items_per_page = 1
        pages = [BlogPost(), BlogPost()]

    site.render()

    output = Path(site.output_path)
    assert (output / "blog" / "blog1" / "index.html").exists()
    assert (output / "blog" / "blog1.html").exists()


def test_standalone_page_with_custom_route_keeps_existing_slug_only_behavior(slug_site):
    site = slug_site
    site.slug_only_urls = True

    @site.page
    class CustomPage(Page):
        content = "Custom"
        slug = "custom"
        routes = ["customroute"]

    site.render()

    output = Path(site.output_path)
    assert (output / "customroute" / "custom.html").exists()
    assert (output / "custom" / "index.html").exists()
    assert not (output / "customroute" / "custom" / "index.html").exists()
