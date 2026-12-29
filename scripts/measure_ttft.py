import argparse
import json
import time

from urllib.request import Request, urlopen

from scripts.verify_environment import load_config
from scripts.token_accounting import TokenUsage


def measure_ttft(prompt):

    config = load_config()

    payload = {
        "model": config["CHAT_MODEL"],
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "stream": True,
        "options": {
            "temperature": float(config["TEMPERATURE"]),
            "seed": int(config["SEED"]),
            "num_predict": int(config["MAX_OUTPUT_TOKENS"])
        }
    }

    request = Request(
        config["OLLAMA_BASE_URL"] + "/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    first_event_ms = None
    first_generated_ms = None
    ttft_ms = None
    final_chunk = None
    content_parts = []
    chunk_count = 0

    start = time.perf_counter()

    with urlopen(request, timeout=120) as response:

        for line in response:

            if not line.strip():
                continue

            elapsed_ms = (time.perf_counter() - start) * 1000

            chunk = json.loads(line)

            if "error" in chunk:
                raise RuntimeError(chunk["error"])

            chunk_count += 1

            if first_event_ms is None:
                first_event_ms = elapsed_ms

            message = chunk.get("message", {})
            content = message.get("content", "")
            thinking = message.get("thinking", "")

            if (content or thinking) and first_generated_ms is None:
                first_generated_ms = elapsed_ms

            if content:
                if ttft_ms is None:
                    ttft_ms = elapsed_ms

                content_parts.append(content)

            if chunk.get("done") is True:
                final_chunk = chunk
                break

    total_latency_ms = (time.perf_counter() - start) * 1000

    if final_chunk is None:
        raise RuntimeError("Incomplete streaming response")

    if ttft_ms is None:
        raise RuntimeError("No visible answer content received")

    usage = TokenUsage(
        input_tokens=final_chunk["prompt_eval_count"],
        output_tokens=final_chunk["eval_count"],
        cached_tokens=final_chunk.get("prompt_eval_cached_count")
    )

    return {
        "model": final_chunk["model"],
        "first_event_ms": round(first_event_ms, 3),
        "first_generated_ms": round(first_generated_ms, 3),
        "ttft_ms": round(ttft_ms, 3),
        "total_latency_ms": round(total_latency_ms, 3),
        "chunk_count": chunk_count,
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "cached_tokens": usage.cached_tokens,
        "total_tokens": usage.total_tokens,
        "finish_reason": final_chunk.get("done_reason"),
        "content": "".join(content_parts)
    }


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--prompt", required=True)

    args = parser.parse_args()

    result = measure_ttft(args.prompt)

    print(json.dumps(result, indent=2))
