#!/usr/bin/env python3
"""Convert one guidebook Markdown manuscript into KQT game data and a static web page."""

import argparse
import html
import json
import re
from pathlib import Path

FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*(?:\n|\Z)", re.S)
SECTION = re.compile(r"^##\s+([a-z0-9_]+)\s*:\s*(.+?)\s*$")
RECIPE = re.compile(r"!recipe\[([^\]]+)\]")
LINK = re.compile(r"\[\[([^\]|]+?)(?:\|([^\]]+?))?\]\]")
ITEM = re.compile(r"\{item:([^}\s]+)(?:\s+\d+)?\}")
COLOR = re.compile(r"&[0-9a-fklmnor]")


def parse(source: str) -> dict:
    text = source.replace("\r\n", "\n")
    meta = {}
    body = text
    match = FRONTMATTER.match(text)
    if match:
        for line in match.group(1).splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip()
        body = text[match.end():]

    for key in ("namespace", "chapter", "locale"):
        if not re.fullmatch(r"[a-z0-9_.-]+", meta.get(key, "")):
            raise ValueError(f"frontmatter '{key}' must be a lower-case id")

    chapter_title = meta.get("title", "")
    intro = []
    sections = []
    current = None
    for raw in body.splitlines():
        line = raw.rstrip()
        heading = line.strip()
        if heading.startswith("# "):
            chapter_title = heading[2:].strip()
            continue
        section = SECTION.match(line)
        if section:
            current = {"id": section.group(1), "title": section.group(2), "lines": []}
            sections.append(current)
            continue
        if heading.startswith("##"):
            raise ValueError(f"a section must be '## id: Title': {line}")
        if current is None:
            if heading:
                intro.append(heading)
        elif line:
            current["lines"].append(line)

    if not chapter_title:
        raise ValueError("the chapter needs a title (frontmatter title or a '# ' heading)")
    if not sections:
        raise ValueError("the manuscript needs at least one '## id: Title' section")
    return {"meta": meta, "title": chapter_title, "intro": intro, "sections": sections}


def markup_line(line: str) -> str:
    line = RECIPE.sub(lambda m: "{embed:" + m.group(1).strip() + "}", line)
    return LINK.sub(lambda m: "{quest:" + m.group(1).strip() + " " + (m.group(2) or m.group(1)).strip() + "}", line)


def description(section: dict) -> str:
    return "\n".join(markup_line(line) for line in section["lines"])


def game_data(parsed: dict):
    meta = parsed["meta"]
    ns = meta["namespace"]
    chapter = meta["chapter"]
    nodes = {}
    lang = {f"progression.{ns}.{chapter}.title": parsed["title"]}
    for index, section in enumerate(parsed["sections"]):
        node = section["id"]
        nodes[node] = {
            "x": index * 3,
            "y": 0,
            "tasks": [],
            "rewards": [],
        }
        lang[f"progression.{ns}.{chapter}.{node}.title"] = section["title"]
        lang[f"progression.{ns}.{chapter}.{node}.desc"] = description(section)
    chapter_json = {
        "icon": {"id": "minecraft:book"},
        "order": 0,
        "layout": "free",
        "decorations": [],
        "defaults": {"shape": "square", "size": 1},
        "nodes": nodes,
    }
    return chapter_json, lang


def web_line(line: str) -> str:
    def recipe(m):
        return ('<span class="recipe">Recipe <code>' + html.escape(m.group(1).strip())
                + '</code></span>')

    def link(m):
        target = m.group(1).strip()
        label = (m.group(2) or m.group(1)).strip()
        anchor = target.rsplit("/", 1)[-1]
        return f'<a href="#{html.escape(anchor)}">{html.escape(label)}</a>'

    escaped = html.escape(COLOR.sub("", line), quote=False)
    escaped = RECIPE.sub(recipe, escaped)
    escaped = ITEM.sub(lambda m: "<code>" + html.escape(m.group(1)) + "</code>", escaped)
    return LINK.sub(link, escaped)


def web_page(parsed: dict) -> str:
    ns = parsed["meta"]["namespace"]
    chapter = parsed["meta"]["chapter"]
    locale = parsed["meta"]["locale"]
    parts = [
        "<!DOCTYPE html>",
        '<html lang="' + html.escape(locale.replace("_", "-")) + '">',
        "<head>",
        '  <meta charset="utf-8">',
        '  <meta name="viewport" content="width=device-width, initial-scale=1">',
        "  <title>" + html.escape(parsed["title"]) + "</title>",
        "  <style>",
        "    body{max-width:46rem;margin:2rem auto;padding:0 1rem;font:16px/1.7 sans-serif}",
        "    h1{border-bottom:2px solid #888;padding-bottom:.4rem}",
        "    h2{margin-top:2rem}",
        "    .recipe{display:block;border:1px solid #bbb;border-radius:6px;padding:.4rem .8rem;margin:.6rem 0;background:#f6f6f6}",
        "    code{font-family:monospace}",
        "  </style>",
        "</head>",
        "<body>",
        "  <h1>" + html.escape(parsed["title"]) + "</h1>",
    ]
    for line in parsed["intro"]:
        parts.append("  <p>" + web_line(line) + "</p>")
    for section in parsed["sections"]:
        parts.append('  <h2 id="' + html.escape(section["id"]) + '">' + html.escape(section["title"]) + "</h2>")
        for line in section["lines"]:
            parts.append("  <p>" + web_line(line) + "</p>")
    parts.extend(["</body>", "</html>", ""])
    return "\n".join(parts)


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Markdown manuscript")
    parser.add_argument("--out", required=True, type=Path, help="Output directory")
    args = parser.parse_args()

    parsed = parse(args.source.read_text(encoding="utf-8"))
    meta = parsed["meta"]
    game = args.out / "game" / "data" / meta["namespace"] / "progression"
    chapter_json, lang = game_data(parsed)
    write_json(game / "chapters" / (meta["chapter"] + ".json"), chapter_json)
    write_json(game / "lang" / (meta["locale"] + ".json"), lang)
    page = args.out / "web" / (meta["namespace"] + "-" + meta["chapter"] + "-" + meta["locale"] + ".html")
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(web_page(parsed), encoding="utf-8")

    print(f"chapter: {game / 'chapters' / (meta['chapter'] + '.json')}")
    print(f"lang:    {game / 'lang' / (meta['locale'] + '.json')}")
    print(f"html:    {page}")


if __name__ == "__main__":
    main()
