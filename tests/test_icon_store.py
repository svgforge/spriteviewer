"""Tests for parsing and rendering SVG sprites."""

import gzip
import xml.etree.ElementTree as ET
import zipfile

import pytest
from PySide6.QtGui import QImage

from spriteviewer.icon_store import IconStore, has_resvg, resolve_renderer

SPRITE = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <symbol id="icon-a" viewBox="0 0 24 24">
    <rect width="24" height="24" fill="#000000"/>
  </symbol>
  <symbol id="icon-b" viewBox="0 0 10 10">
    <circle cx="5" cy="5" r="5" fill="#ff0000"/>
  </symbol>
  <symbol>
    <rect width="1" height="1"/>
  </symbol>
</svg>
"""


def test_extract_uses_symbol_ids_in_order():
    store = IconStore(xml=SPRITE)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]


def test_extract_skips_symbols_without_id():
    store = IconStore(xml=SPRITE)

    assert all(icon.id for icon in store.icons)


def test_each_icon_is_a_standalone_svg_document():
    store = IconStore(xml=SPRITE)

    for icon in store.icons:
        assert icon.svg.startswith("<svg")
        assert "viewBox=" in icon.svg


def test_render_returns_image_of_requested_size(qapp):
    store = IconStore(xml=SPRITE, renderer="qtsvg")

    image = store.render(store.icons[0], 32)

    assert not image.isNull()
    assert image.width() == 32
    assert image.height() == 32


def test_resolve_renderer_qtsvg():
    assert resolve_renderer("qtsvg") == "qtsvg"


def test_default_renderer_is_qtsvg():
    assert IconStore(xml=SPRITE).renderer == "qtsvg"


def test_set_renderer_switches_backend():
    store = IconStore(xml=SPRITE)

    store.set_renderer("qtsvg")

    assert store.renderer == "qtsvg"


def test_set_renderer_unknown_raises():
    store = IconStore(xml=SPRITE)

    with pytest.raises(ValueError):
        store.set_renderer("nope")


@pytest.mark.skipif(not has_resvg(), reason="resvg-py is not installed")
def test_set_renderer_to_resvg():
    store = IconStore(xml=SPRITE)

    store.set_renderer("resvg")

    assert store.renderer == "resvg"


def test_resolve_renderer_auto_picks_available_backend():
    assert resolve_renderer("auto") == ("resvg" if has_resvg() else "qtsvg")


def test_resolve_renderer_unknown_raises():
    with pytest.raises(ValueError):
        resolve_renderer("nope")


@pytest.mark.skipif(has_resvg(), reason="resvg-py is installed")
def test_explicit_resvg_without_package_raises():
    with pytest.raises(RuntimeError):
        resolve_renderer("resvg")


def test_reads_gzip_compressed_sprite(tmp_path):
    sprite = tmp_path / "sprite.svg.gz"
    sprite.write_bytes(gzip.compress(SPRITE.encode("utf-8")))

    store = IconStore(sprite)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]


def test_reads_svgz_sprite(tmp_path):
    sprite = tmp_path / "sprite.svgz"
    sprite.write_bytes(gzip.compress(SPRITE.encode("utf-8")))

    store = IconStore(sprite)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]


def test_reads_zip_containing_single_svg(tmp_path):
    sprite = tmp_path / "sprite.svg.zip"
    with zipfile.ZipFile(sprite, "w") as archive:
        archive.writestr("sprite.svg", SPRITE)

    store = IconStore(sprite)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]


def test_reads_zip_containing_nested_single_svg(tmp_path):
    sprite = tmp_path / "sprite.svg.zip"
    with zipfile.ZipFile(sprite, "w") as archive:
        archive.writestr("icons/sprite.svg", SPRITE)

    store = IconStore(sprite)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]


def test_zip_without_svg_raises(tmp_path):
    sprite = tmp_path / "sprite.svg.zip"
    with zipfile.ZipFile(sprite, "w") as archive:
        archive.writestr("readme.txt", "no svg here")

    with pytest.raises(ValueError):
        IconStore(sprite)


def test_zip_with_multiple_svgs_raises(tmp_path):
    sprite = tmp_path / "sprite.svg.zip"
    with zipfile.ZipFile(sprite, "w") as archive:
        archive.writestr("one.svg", SPRITE)
        archive.writestr("two.svg", SPRITE)

    with pytest.raises(ValueError):
        IconStore(sprite)


def test_reads_plain_svg_file(tmp_path):
    sprite = tmp_path / "sprite.svg"
    sprite.write_text(SPRITE, encoding="utf-8")

    store = IconStore(sprite)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]


def test_parse_viewbox_accepts_commas():
    sprite = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <symbol id="icon-a" viewBox="0,0,24,24"><rect width="24" height="24"/></symbol>
</svg>
"""
    store = IconStore(xml=sprite)

    assert store.icons[0].svg.startswith("<svg")
    assert 'viewBox="0.0 0.0 24.0 24.0"' in store.icons[0].svg


def test_parse_viewbox_accepts_mixed_commas_and_whitespace():
    sprite = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <symbol id="icon-a" viewBox="0, 0, 24, 24"><rect width="24" height="24"/></symbol>
</svg>
"""
    store = IconStore(xml=sprite)

    assert 'viewBox="0.0 0.0 24.0 24.0"' in store.icons[0].svg


def test_symbol_without_viewbox_falls_back_to_root_viewbox():
    sprite = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16">
  <symbol id="icon-a"><rect width="16" height="16"/></symbol>
</svg>
"""
    store = IconStore(xml=sprite)

    assert 'viewBox="0.0 0.0 16.0 16.0"' in store.icons[0].svg


def test_renderer_name():
    store = IconStore(xml=SPRITE, renderer="qtsvg")

    assert store.renderer_name() == "QtSvg (SVG Tiny)"


def test_path_and_xml_none_raise_clear_error():
    with pytest.raises(ValueError, match="either 'path' or 'xml' must be provided"):
        IconStore()


def test_rejects_xml_entity_expansion():
    xml = """\
<?xml version="1.0"?>
<!DOCTYPE svg [
  <!ENTITY boom "boom">
]>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1">
  <symbol id="a" viewBox="0 0 1 1"><rect width="1" height="1"/></symbol>
  <text>&boom;</text>
</svg>
"""
    with pytest.raises(Exception) as exc_info:
        IconStore(xml=xml)

    assert "EntitiesForbidden" in type(exc_info.value).__name__


DEFS_SPRITE = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <defs>
    <svg id="icon-a" viewBox="0 0 24 24">
      <rect width="24" height="24" fill="#000000"/>
    </svg>
    <svg id="icon-b" viewBox="0 0 10 10">
      <circle cx="5" cy="5" r="5" fill="#ff0000"/>
    </svg>
  </defs>
</svg>
"""


STACK_SPRITE = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <style>:root>svg{display:none}:root>svg:target{display:block}</style>
  <svg id="icon-a" viewBox="0 0 24 24">
    <rect width="24" height="24" fill="#000000"/>
  </svg>
  <svg id="icon-b" viewBox="0 0 10 10">
    <circle cx="5" cy="5" r="5" fill="#ff0000"/>
  </svg>
</svg>
"""


VIEW_SPRITE = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 34 24">
  <view id="icon-a" viewBox="0 0 24 24"/>
  <view id="icon-b" viewBox="24 0 10 10"/>
  <svg id="icon-a-shape" x="0" y="0" width="24" height="24" viewBox="0 0 24 24">
    <rect width="24" height="24" fill="#000000"/>
  </svg>
  <svg id="icon-b-shape" x="24" y="0" width="10" height="10" viewBox="0 0 10 10">
    <circle cx="5" cy="5" r="5" fill="#ff0000"/>
  </svg>
</svg>
"""


def test_extract_defs_sprite():
    store = IconStore(xml=DEFS_SPRITE)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]
    assert 'viewBox="0.0 0.0 24.0 24.0"' in store.icons[0].svg


def test_extract_stack_sprite():
    store = IconStore(xml=STACK_SPRITE)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]
    assert 'viewBox="0.0 0.0 10.0 10.0"' in store.icons[1].svg


def test_extract_view_sprite():
    store = IconStore(xml=VIEW_SPRITE)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]
    icon_a = ET.fromstring(store.icons[0].svg)
    icon_b = ET.fromstring(store.icons[1].svg)
    assert icon_a.get("viewBox") == "0 0 24 24"
    assert icon_b.get("viewBox") == "0 0 10 10"
    assert icon_a.get("x") is None
    assert icon_b.get("y") is None


VIEW_SPRITE_ALTERNATING = """\
<svg xmlns="http://www.w3.org/2000/svg" width="34" height="24" viewBox="0 0 34 24">
  <style>:root>svg{display:none}:root>view:target+svg{display:block}</style>
  <view id="icon-a" viewBox="0 0 24 24"/>
  <svg x="0" y="0" width="24" height="24" viewBox="0 0 24 24">
    <rect width="24" height="24" fill="#000000"/>
  </svg>
  <view id="icon-b" viewBox="24 0 10 10"/>
  <svg x="24" y="0" width="10" height="10" viewBox="0 0 10 10">
    <circle cx="5" cy="5" r="5" fill="#ff0000"/>
  </svg>
</svg>
"""


def test_extract_view_sprite_pairs_alternating_views():
    store = IconStore(xml=VIEW_SPRITE_ALTERNATING)

    assert [icon.id for icon in store.icons] == ["icon-a", "icon-b"]
    assert store.icons[0].svg.count("<svg") == 1
    assert "<style" not in store.icons[0].svg


def _visible_pixels(image) -> int:
    image = image.convertToFormat(QImage.Format.Format_ARGB32)
    return sum(
        1
        for y in range(image.height())
        for x in range(image.width())
        if (image.pixel(x, y) >> 24) & 0xFF
    )


def test_render_defs_sprite(qapp):
    store = IconStore(xml=DEFS_SPRITE, renderer="qtsvg")

    image = store.render(store.icons[0], 32)

    assert not image.isNull()
    assert image.width() == 32


def test_render_stack_sprite(qapp):
    store = IconStore(xml=STACK_SPRITE, renderer="qtsvg")

    image = store.render(store.icons[1], 32)

    assert not image.isNull()
    assert image.width() == 32


def test_render_view_sprite(qapp):
    store = IconStore(xml=VIEW_SPRITE, renderer="qtsvg")

    image = store.render(store.icons[0], 32)

    assert image.width() == 32
    assert _visible_pixels(image) > 0


def test_render_alternating_view_sprite(qapp):
    store = IconStore(xml=VIEW_SPRITE_ALTERNATING, renderer="qtsvg")

    image = store.render(store.icons[1], 32)

    assert _visible_pixels(image) > 0


def test_view_without_icon_shape_falls_back_to_cropped_sprite():
    xml = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 34 24">
  <view id="icon-a" viewBox="0 0 24 24"/>
  <g transform="translate(0 0)">
    <rect width="24" height="24" fill="#000000"/>
  </g>
</svg>
"""
    store = IconStore(xml=xml)

    assert 'viewBox="0.0 0.0 24.0 24.0"' in store.icons[0].svg


@pytest.mark.skipif(not has_resvg(), reason="resvg-py is not installed")
def test_resvg_failure_warns_and_falls_back_to_qtsvg(qapp, monkeypatch):
    import spriteviewer.icon_store as icon_store_module

    def broken_resvg(**_kwargs):
        raise RuntimeError("resvg exploded")

    monkeypatch.setattr(icon_store_module, "_resvg_svg_to_bytes", broken_resvg)
    store = IconStore(xml=SPRITE, renderer="resvg")

    with pytest.warns(UserWarning, match="resvg failed"):
        image = store.render(store.icons[0], 32)

    assert _visible_pixels(image) > 0
