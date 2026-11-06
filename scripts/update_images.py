"""Update both GitOps image tags together, without a YAML dependency."""
import argparse
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
IMAGE_NAMES = {"board-app-backend", "board-app-frontend"}


def update_images(path, tag):
    if not re.fullmatch(r"sha-[0-9a-f]{40}", tag):
        raise ValueError("tag must be sha- followed by the full lowercase Git SHA")
    data = json.loads(path.read_text(encoding="utf-8"))
    images = data["images"]
    if len(images) != 2 or {item["name"] for item in images} != IMAGE_NAMES:
        raise ValueError("expected exactly the frontend and backend images")
    for image in images:
        if image["newName"] != "gon22/" + image["name"]:
            raise ValueError("unexpected Docker Hub image owner or name")
        image["newTag"] = tag
    if json.loads(path.read_text(encoding="utf-8")) == data:
        return False
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", help="sha-<40-character source commit SHA>")
    args = parser.parse_args()
    try:
        changed = update_images(ROOT / "k8s/app/Kustomization", args.tag)
    except (ValueError, KeyError) as error:
        parser.error(str(error))
    print("Updated both image tags" if changed else "Image tags already match")


if __name__ == "__main__":
    main()
