import argparse
import json
import time

from dataclasses import dataclass, asdict
from urllib.request import Request, urlopen

from scripts.verify_environment import load_config
from scripts.token_accounting import TokenUsage


@dataclass(frozen=True)
class LlmResponse:
    model: str
    content: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cached_tokens: int | None
    latency_ms: float
    finish_reason: str


class OllamaClient:

    def __init__(self, config):
        self.config = config
        self.base_url = config["OLLAMA_BASE_URL"]
        self.model = config["CHAT_MODEL"]

    def chat(self, prompt, api="openai"):

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False
        }

        temperature = float(self.config["TEMPERATURE"])
        seed = int(self.config["SEED"])
        limit = int(self.config["MAX_OUTPUT_TOKENS"])

        if api == "native":
            endpoint = "/api/chat"

            payload["options"] = {
                "temperature": temperature,
                "seed": seed,
                "num_predict": limit
            }

        elif api == "openai":
            endpoint = "/v1/chat/completions"

            payload.update({
                "temperature": temperature,
                "seed": seed,
                "max_tokens": limit
            })

        else:
            raise ValueError(f"Unsupported API: {api}")

        request = Request(
            self.base_url + endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json"
            },
            method="POST"
        )

        start = time.perf_counter()

        with urlopen(request, timeout=120) as response:
            result = json.load(response)

        latency_ms = (time.perf_counter() - start) * 1000

        return normalize_response(
            result, api, latency_ms
        )


def normalize_response(result, api, latency_ms):

    if "error" in result:
        raise RuntimeError(result["error"])

    if api == "native":
        if result.get("done") is not True:
            raise RuntimeError("Incomplete native response")

        input_tokens = result["prompt_eval_count"]
        output_tokens = result["eval_count"]
        cached_tokens = result.get(
            "prompt_eval_cached_count"
        )

        content = result["message"]["content"]
        finish_reason = result["done_reason"]

    elif api == "openai":
        usage = result["usage"]
        choice = result["choices"][0]

        input_tokens = usage["prompt_tokens"]
        output_tokens = usage["completion_tokens"]

        cached_tokens = (
            usage.get("prompt_tokens_details") or {}
        ).get("cached_tokens")

        content = choice["message"]["content"]
        finish_reason = choice["finish_reason"]

    else:
        raise ValueError(f"Unsupported API: {api}")

    tokens = TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens
    )

    if api == "openai":
        tokens.validate_reported_total(
            result["usage"]["total_tokens"]
        )

    return LlmResponse(
        model=result["model"],
        content=content,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=tokens.total_tokens,
        cached_tokens=cached_tokens,
        latency_ms=round(latency_ms, 3),
        finish_reason=finish_reason
    )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--api",
        choices=["native", "openai"],
        default="openai"
    )

    parser.add_argument("--prompt", required=True)

    args = parser.parse_args()

    client = OllamaClient(load_config())

    response = client.chat(
        args.prompt,
        api=args.api
    )

    print(json.dumps(asdict(response), indent=2))


if __name__ == "__main__":
    main()
