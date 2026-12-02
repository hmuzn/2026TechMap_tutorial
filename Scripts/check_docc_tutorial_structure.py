#!/usr/bin/env python3
"""Check that a rendered DocC archive contains the authored tutorial content."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit


CATALOG = Path(__file__).resolve().parent.parent / "SpatialObjectDrums.docc"
TOC = CATALOG / "SpatialObjectDrums.tutorial"
CHAPTER = re.compile(r'^[ \t]*@Chapter\(name:\s*"([^"]+)"\)\s*\{', re.M)
TUTORIAL_REFERENCE = re.compile(r'^[ \t]*@TutorialReference\(tutorial:\s*"doc:([^"]+)"\)', re.M)
SECTION = re.compile(r'^[ \t]*@Section\(title:\s*"([^"]+)"\)\s*\{', re.M)
STEP = re.compile(r"^[ \t]*@Step\s*\{", re.M)
MEDIA = re.compile(r'^[ \t]*@(Image|Video)\(source:\s*"([^"]+)"', re.M)
CODE = re.compile(r'^[ \t]*@Code\(name:\s*"([^"]+)",\s*file:\s*"([^"]+)"', re.M)


def read_render_node(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def split_directives(source: str, pattern: re.Pattern[str]) -> list[tuple[str, str]]:
    parts = pattern.split(source)
    return list(zip(parts[1::2], parts[2::2]))


def check_media(
    source: str, rendered_media: list[str], references: dict, archive: Path, location: str
) -> None:
    authored_media = MEDIA.findall(source)
    if rendered_media != [filename for _, filename in authored_media]:
        raise ValueError(f"{location}: rendered media references differ")

    for directive, filename in authored_media:
        kind = directive.lower()
        reference = references.get(filename, {})
        variants = reference.get("variants", [])
        if reference.get("type") != kind or not variants:
            raise ValueError(f"{location}: no rendered {kind} reference for {filename}")

        asset_directory = f"/{kind}s/"
        for variant in variants:
            url_path = unquote(urlsplit(variant["url"]).path)
            _, separator, relative_asset = url_path.partition(asset_directory)
            asset_path = Path(relative_asset)
            if not separator or asset_path.is_absolute() or ".." in asset_path.parts:
                raise ValueError(f"{location}: unexpected asset URL {url_path!r}")
            asset = archive / f"{kind}s" / asset_path
            if not asset.is_file() or asset.stat().st_size == 0:
                raise ValueError(f"{location}: missing packaged media {asset.relative_to(archive)}")


def check_code(source: str, rendered_step: dict, references: dict, location: str) -> None:
    authored_code = CODE.search(source)
    expected_code = authored_code.group(2) if authored_code else None
    if rendered_step.get("code") != expected_code:
        raise ValueError(f"{location}: rendered code reference differs")
    if not authored_code:
        return

    rendered_code = references.get(expected_code, {})
    if rendered_code.get("fileName") != authored_code.group(1):
        raise ValueError(f"{location}: rendered code filename differs")
    lines = rendered_code.get("content", [])
    highlights = rendered_code.get("highlights", [])
    if not highlights or any(not 1 <= highlight["line"] <= len(lines) for highlight in highlights):
        raise ValueError(f"{location}: missing or invalid rendered code highlights")


def check_lesson(source: Path, node: dict, archive: Path) -> int:
    authored_sections = split_directives(source.read_text(encoding="utf-8"), SECTION)
    rendered_sections = [
        task
        for section in node["sections"]
        if section["kind"] == "tasks"
        for task in section["tasks"]
    ]
    rendered_titles = [task["title"] for task in rendered_sections]
    authored_titles = [title for title, _ in authored_sections]
    if not authored_titles or rendered_titles != authored_titles:
        raise ValueError(
            f"{source.name}: section order differs. "
            f"Expected {authored_titles!r}, rendered {rendered_titles!r}"
        )

    references = node["references"]
    total_steps = 0
    for (title, body), rendered_section in zip(authored_sections, rendered_sections):
        location = f"{source.name} / {title}"
        intro = rendered_section.get("contentSection", [])
        if not intro or not any(block.get("content") or block.get("media") for block in intro):
            raise ValueError(f"{location}: missing section introduction in rendered DocC")

        authored_intro, *authored_steps = STEP.split(body)
        check_media(
            authored_intro,
            [block["media"] for block in intro if block.get("media")],
            references,
            archive,
            location,
        )
        rendered_steps = rendered_section["stepsSection"]
        if len(authored_steps) != len(rendered_steps):
            raise ValueError(
                f"{location}: expected {len(authored_steps)} steps, "
                f"rendered {len(rendered_steps)}"
            )

        for number, (authored_step, rendered_step) in enumerate(
            zip(authored_steps, rendered_steps), start=1
        ):
            step_location = f"{location}, step {number}"
            check_code(authored_step, rendered_step, references, step_location)
            media = rendered_step.get("media")
            check_media(authored_step, [media] if media else [], references, archive, step_location)

        total_steps += len(rendered_steps)
    return total_steps


def check_archive(archive: Path) -> None:
    lessons = {path.stem: path for path in (CATALOG / "Tutorials").glob("*.tutorial")}
    authored_chapters = split_directives(TOC.read_text(encoding="utf-8"), CHAPTER)
    toc_references = [
        reference for _, body in authored_chapters for reference in TUTORIAL_REFERENCE.findall(body)
    ]
    if not lessons or sorted(toc_references) != sorted(lessons):
        raise ValueError("The tutorial index must reference every lesson exactly once")

    tutorial_data = archive / "data" / "tutorials"
    toc_slug = TOC.stem.lower()
    toc_node = read_render_node(tutorial_data / f"{toc_slug}.json")
    rendered_chapters = [
        chapter for section in toc_node["sections"] for chapter in section.get("chapters", [])
    ]
    if [chapter["name"] for chapter in rendered_chapters] != [name for name, _ in authored_chapters]:
        raise ValueError("The rendered tutorial index differs from the authored chapter order")

    for (name, body), chapter in zip(authored_chapters, rendered_chapters):
        rendered_references = [
            tutorial.rsplit("/", 1)[-1].lower() for tutorial in chapter["tutorials"]
        ]
        authored_references = [reference.lower() for reference in TUTORIAL_REFERENCE.findall(body)]
        if rendered_references != authored_references:
            raise ValueError(f"{name}: the rendered lesson order differs from the authored chapter")
        image = chapter.get("image")
        check_media(body, [image] if image else [], toc_node["references"], archive, name)

    total_steps = 0
    for reference in toc_references:
        node = read_render_node(tutorial_data / toc_slug / f"{reference.lower()}.json")
        total_steps += check_lesson(lessons[reference], node, archive)
    print(f"Verified DocC structure for {len(lessons)} lessons and {total_steps} steps.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="path to the rendered DocC archive")
    args = parser.parse_args()
    try:
        check_archive(args.archive)
    except (OSError, KeyError, ValueError) as error:
        print(f"DocC structure validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
