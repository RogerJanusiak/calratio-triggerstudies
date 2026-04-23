#!/usr/bin/env python3
"""Build the static site from website/comparisons/*.yaml."""

import shutil
import yaml
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

WEBSITE_DIR = Path(__file__).parent
COMPARISONS_DIR = WEBSITE_DIR / "comparisons"
IMAGES_DIR = WEBSITE_DIR / "images"
OUTPUT_DIR = WEBSITE_DIR / "public"


def load_results():
    results = []
    for yaml_file in sorted(COMPARISONS_DIR.glob("*.yaml")):
        with open(yaml_file) as f:
            data = yaml.safe_load(f)
        study = data.get("category", yaml_file.stem)
        for i, c in enumerate(data.get("comparisons", [])):
            c.setdefault("description", "")
            c.setdefault("archived", False)
            c.setdefault("tags", [])
            c.setdefault("plots", [])
            c.setdefault("deprecated", "")
            c["study"] = study
            c["_id"] = f"{yaml_file.stem}_{i}"
            results.append(c)
    return results


def collect_metadata(results):
    studies = sorted({c["study"] for c in results})
    tags = sorted({tag for c in results for tag in c["tags"]})
    return studies, tags


def build():
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Copy images into public/images/
    out_images = OUTPUT_DIR / "images"
    if out_images.exists():
        shutil.rmtree(out_images)
    if IMAGES_DIR.exists():
        shutil.copytree(IMAGES_DIR, out_images)
    else:
        out_images.mkdir()

    results = load_results()
    studies, tags = collect_metadata(results)

    env = Environment(loader=FileSystemLoader(str(WEBSITE_DIR)))
    template = env.get_template("template.html")

    html = template.render(
        results=results,
        studies=studies,
        tags=tags,
    )

    (OUTPUT_DIR / "index.html").write_text(html)
    out = OUTPUT_DIR / "index.html"
    print(f"Built {len(results)} results -> {out}")


if __name__ == "__main__":
    build()
