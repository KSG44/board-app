"""Create the Django key in a verified VM context without printing or rotating it."""
import argparse
import json
import secrets
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True, help="verified VirtualBox cluster context")
    args = parser.parse_args()
    command = ["kubectl", "--context", args.context, "-n", "board-app"]
    existing = subprocess.run(
        [*command, "get", "secret", "board-app-secret", "--ignore-not-found", "-o", "name"],
        check=True, capture_output=True, text=True,
    )
    if existing.stdout.strip():
        print("board-app-secret already exists; key unchanged")
        return
    manifest = {
        "apiVersion": "v1", "kind": "Secret",
        "metadata": {"name": "board-app-secret", "namespace": "board-app"},
        "type": "Opaque",
        "stringData": {"DJANGO_SECRET_KEY": secrets.token_urlsafe(50)},
    }
    subprocess.run([*command, "create", "-f", "-"], input=json.dumps(manifest), text=True, check=True)


if __name__ == "__main__":
    main()
