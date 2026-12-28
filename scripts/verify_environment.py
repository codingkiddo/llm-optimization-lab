import json
import platform
import subprocess
import sys

from pathlib import Path
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "lab.env"


def load_config():
    config = {}

    for line in CONFIG.read_text().splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        key, value = line.split("=", 1)
        config[key.strip()] = value.strip()

    return config


def check(condition, message):
    if not condition:
        raise RuntimeError(message)

    print(f"PASS: {message}")


def command(*args):
    result = subprocess.run(
        args,
        capture_output=True,
        text=True,
        timeout=15,
        check=True
    )

    output = result.stdout.strip()
    print(output)

    if result.stderr.strip():
        print("NOTE:", result.stderr.strip())

    return output


def get_json(url):
    with urlopen(url, timeout=10) as response:
        return json.load(response)


def main():
    print("=" * 60)
    print("LLM OPTIMIZATION LAB - ENVIRONMENT VERIFICATION")
    print("=" * 60)

    config = load_config()

    print("\n[1] Configuration")
    check(
        config["OLLAMA_BASE_URL"] == "http://127.0.0.1:11434",
        "Ollama URL"
    )
    check(
        config["HEADROOM_BASE_URL"] == "http://127.0.0.1:8787",
        "Headroom URL"
    )

    print("\n[2] System")
    print("Platform:", platform.platform())
    print("Architecture:", platform.machine())
    print("Python:", platform.python_version())

    check(
        sys.version_info >= (3, 13),
        "Python 3.13 or higher"
    )

    print("\n[3] Installed tools")
    command("uv", "--version")
    command("headroom", "--version")
    command("ollama", "--version")

    print("\n[4] Ollama server")
    base_url = config["OLLAMA_BASE_URL"]

    version = get_json(f"{base_url}/api/version")
    print("Server version:", version["version"])

    print("\n[5] Available models")
    response = get_json(f"{base_url}/v1/models")

    models = {
        model["id"] for model in response["data"]
    }

    for model in sorted(models):
        print(" -", model)

    check(
        config["CHAT_MODEL"] in models,
        "Configured chat model available"
    )

    check(
        config["EMBEDDING_MODEL"] in models,
        "Configured embedding model available"
    )

    print("\n[6] Runtime controls")

    check(
        int(config["MAX_OUTPUT_TOKENS"]) > 0,
        "Bounded output tokens"
    )

    check(
        int(config["HEADROOM_REQUEST_TIMEOUT"]) == 120,
        "Configured request timeout"
    )

    check(
        int(config["HEADROOM_RETRY_MAX_ATTEMPTS"]) == 1,
        "Configured single upstream attempt"
    )

    check(
        config["HEADROOM_OFFLINE"] == "1",
        "Offline compression policy configured"
    )

    print("\n" + "=" * 60)
    print("ENVIRONMENT QUALIFICATION: PASS")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nENVIRONMENT QUALIFICATION: FAIL - {exc}",
              file=sys.stderr)
        sys.exit(1)
