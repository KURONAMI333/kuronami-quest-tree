#!/usr/bin/env python3
"""Tests for the guidebook converter: stdlib only, no Gradle or Minecraft."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import guidebook_build as gb

SOURCE = """\
---
namespace: kqt_guide
chapter: intro
locale: ja_jp
title: 工業への入門
---

# 工業への入門

この章では工具を作ります。

## getting_started: はじめに

{item:minecraft:raw_iron} を {embed:minecraft:iron_ingot} で熔かす。

!recipe[minecraft:iron_pickaxe]

## first_pickaxe: つるはし

鉄のつるはしを作る。
"""


class GuidebookBuildTest(unittest.TestCase):
    def test_one_source_writes_game_and_web(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            source = out / "source.md"
            source.write_text(SOURCE, encoding="utf-8")
            paths = gb.build(source, out / "generated")
            chapter = json.loads(paths["chapter"].read_text(encoding="utf-8"))
            lang = json.loads(paths["lang"].read_text(encoding="utf-8"))
            page = paths["html"].read_text(encoding="utf-8")
        self.assertEqual(set(chapter["nodes"]), {"getting_started", "first_pickaxe"})
        self.assertEqual(lang["progression.kqt_guide.intro.getting_started.desc"],
                         "{item:minecraft:raw_iron} を {embed:minecraft:iron_ingot} で熔かす。\n"
                         "{embed:minecraft:iron_pickaxe}")
        self.assertIn('<div class="recipe-grid">', page)
        self.assertIn('生鉄', page)
        self.assertIn('鉄のつるはし', page)
        self.assertIn('iron_ingot', page)

    def test_duplicate_section_id_is_an_error(self):
        source = SOURCE.replace("## first_pickaxe: つるはし", "## getting_started: 別の章")
        with self.assertRaisesRegex(ValueError, "duplicate section id"):
            gb.parse(source)

    def test_invalid_ids_are_rejected(self):
        for namespace in ("..", "a/b", "", ".hidden", "bad..dot", "A/B"):
            with self.subTest(namespace=namespace):
                with self.assertRaises(ValueError):
                    gb.parse(SOURCE.replace("namespace: kqt_guide", "namespace: " + namespace))
        with self.assertRaises(ValueError):
            gb.parse(SOURCE.replace("## getting_started:", "## bad/id:"))

    def test_web_tokens_are_converted_once(self):
        page = gb.web_page(gb.parse(SOURCE))
        self.assertNotIn("!recipe[", page)
        self.assertNotIn("{embed:", page)
        self.assertNotIn("{item:", page)
        self.assertNotIn("&amp;amp;", page)
        self.assertIn('<div class="recipe">', page)
        self.assertIn('<span class="item-inline">', page)

    def test_markup_and_colour_codes_are_escaped(self):
        page = gb.web_page(gb.parse(SOURCE + "&a<tag>"))
        self.assertIn("&lt;tag&gt;", page)
        self.assertNotIn("&a", page)

    def test_two_chapters_share_one_lang_file(self):
        second = (SOURCE.replace("chapter: intro", "chapter: advanced")
                  .replace("## getting_started: はじめに", "## advanced_start: 応用"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            first = out / "first.md"
            other = out / "second.md"
            first.write_text(SOURCE, encoding="utf-8")
            other.write_text(second, encoding="utf-8")
            gb.build(first, out / "generated")
            paths = gb.build(other, out / "generated")
            lang = json.loads(paths["lang"].read_text(encoding="utf-8"))
        self.assertEqual(lang["progression.kqt_guide.intro.getting_started.title"], "はじめに")
        self.assertEqual(lang["progression.kqt_guide.advanced.advanced_start.title"], "応用")
        self.assertEqual(lang["progression.kqt_guide.intro.title"], "工業への入門")

    def test_conflicting_lang_value_is_an_error(self):
        changed = SOURCE.replace("## getting_started: はじめに", "## getting_started: 別の名前")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            first = out / "first.md"
            other = out / "second.md"
            first.write_text(SOURCE, encoding="utf-8")
            other.write_text(changed, encoding="utf-8")
            gb.build(first, out / "generated")
            with self.assertRaisesRegex(ValueError, "conflicting lang key"):
                gb.build(other, out / "generated")

    def test_intro_keeps_paragraph_breaks_in_game_data(self):
        source = SOURCE.replace("この章では工具を作ります。", "最初の段落。\n\n次の段落。")
        parsed = gb.parse(source)
        self.assertEqual(parsed["intro"], ["最初の段落。", "", "次の段落。"])
        game, lang = gb.game_data(parsed)
        self.assertEqual(lang["progression.kqt_guide.intro.intro"], "最初の段落。\n\n次の段落。")
        self.assertNotIn("<p></p>", gb.web_page(parsed))


if __name__ == "__main__":
    unittest.main()
