#!/usr/bin/env python3
"""Build the static GitHub Pages site from website/comparisons/*.yaml."""

import shutil
import yaml
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

WEBSITE_DIR = Path(__file__).parent
COMPARISONS_DIR = WEBSITE_DIR / "comparisons"
IMAGES_DIR = WEBSITE_DIR / "images"
OUTPUT_DIR = WEBSITE_DIR / "public"


def load_comparisons():
    comparisons = []
    for yaml_file in sorted(COMPARISONS_DIR.glob("*.yaml")):
        with open(yaml_file) as f:
            data = yaml.safe_load(f)
        category = data.get("category", yaml_file.stem)
        for i, c in enumerate(data.get("comparisons", [])):
            c.setdefault("description", "")
            c.setdefault("archived", False)
            c.setdefault("tags", [])
            c.setdefault("plots", [])
            c["category"] = category
            c["_id"] = f"{yaml_file.stem}_{i}"
            comparisons.append(c)
    return comparisons


def collect_metadata(comparisons):
    categories = sorted({c["category"] for c in comparisons})
    tags = sorted({tag for c in comparisons for tag in c["tags"]})
    return categories, tags


def build():
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Copy images
    out_images = OUTPUT_DIR / "images"
    if out_images.exists():
        shutil.rmtree(out_images)
    if IMAGES_DIR.exists():
        shutil.copytree(IMAGES_DIR, out_images)
    else:
        out_images.mkdir()

    comparisons = load_comparisons()
    categories, tags = collect_metadata(comparisons)

    env = Environment(loader=FileSystemLoader(str(WEBSITE_DIR)))
    template = env.get_template("template.html")

    html = template.render(
        comparisons=comparisons,
        categories=categories,
        tags=tags,
    )

    (OUTPUT_DIR / "index.html").write_text(html)
    out = OUTPUT_DIR / "index.html"
    print(f"Built {len(comparisons)} comparisons -> {out}")


if __name__ == "__main__":
    build()
