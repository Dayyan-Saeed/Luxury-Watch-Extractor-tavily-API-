import json
import time
from typing import Any, Iterable

import requests
from urllib.parse import urlparse
from tavily import TavilyClient


def _extract_json_array(text: str) -> list[dict[str, Any]]:
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end == -1 or end <= start:
        return []
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return []


def _normalize_item(item: dict[str, Any], source_url: str, source_title: str) -> dict[str, Any]:
    return {
        "brand": str(item.get("brand", "")).strip(),
        "model": str(item.get("model", "")).strip(),
        "reference_number": str(item.get("reference_number", "")).strip() or None,
        "source_url": source_url,
        "source_title": source_title,
    }


def _call_gemini(
    prompt: str,
    gemini_key: str,
    model: str = "gemini-2.5-flash",
    max_retries: int = 3,
) -> str:
    models = [model, "gemini-2.0-flash", "gemini-1.5-flash"]
    seen_models: set[str] = set()
    last_error: Exception | None = None

    for current_model in models:
        if current_model in seen_models:
            continue
        seen_models.add(current_model)

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{current_model}:generateContent"
        payload = {
            "contents": [
                {
                    "parts": [{"text": prompt}],
                }
            ]
        }

        for attempt in range(max_retries + 1):
            try:
                response = requests.post(url, params={"key": gemini_key}, json=payload, timeout=60)
            except requests.RequestException as exc:
                last_error = exc
                if attempt >= max_retries:
                    break
            else:
                if response.status_code == 429:
                    if attempt < max_retries:
                        time.sleep(min(2 ** attempt * 1.5, 12))
                        continue
                    last_error = RuntimeError(f"Gemini model {current_model} is rate limited")
                    break
                if response.status_code in {500, 503} and attempt < max_retries:
                    time.sleep(min(2 ** attempt * 1.5, 12))
                    continue
                response.raise_for_status()
                data = response.json()
                candidates = data.get("candidates", [])
                if not candidates:
                    return ""
                parts = candidates[0].get("content", {}).get("parts", [])
                return "".join(part.get("text", "") for part in parts)

        # Try the next model after retries are exhausted.

    if last_error is not None:
        raise last_error
    return ""


def _search_tavily(tavily: TavilyClient, query: str, max_results: int, max_retries: int = 3) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return tavily.search(
                query=query,
                search_depth="advanced",
                include_raw_content=True,
                max_results=max_results,
            )
        except Exception as exc:
            last_error = exc
            if attempt >= max_retries:
                raise
            time.sleep(min(2 ** attempt * 1.5, 12))

    if last_error is not None:
        raise last_error
    return {}


def extract_watches(
    query: str,
    tavily_key: str,
    gemini_key: str,
    max_results: int = 3,
    model: str = "gemini-2.5-flash",
        exclude_domains: Iterable[str] | None = None,
) -> list[dict[str, Any]]:
    tavily = TavilyClient(api_key=tavily_key)
    response = _search_tavily(tavily=tavily, query=query, max_results=max_results)

    sources: list[dict[str, str]] = []
    prompt_blocks: list[str] = []
    exclude_domains = [d.lower().strip() for d in (exclude_domains or []) if d and d.strip()]

    for result in response.get("results", []):
        source_url = str(result.get("url", "")).strip()
        # Skip excluded domains
        if source_url:
            try:
                netloc = urlparse(source_url).netloc.lower()
            except Exception:
                netloc = source_url.lower()

            simple_netloc = netloc[4:] if netloc.startswith("www.") else netloc
            skip = False
            for ex in exclude_domains:
                if simple_netloc == ex or simple_netloc.endswith("." + ex) or ex in source_url.lower():
                    skip = True
                    break
            if skip:
                continue

        raw_content = result.get("raw_content") or result.get("content") or ""
        if not raw_content.strip():
            continue
        source_url = str(result.get("url", "")).strip()
        source_title = str(result.get("title", "")).strip()
        truncated_content = raw_content[:6000]
        sources.append({"url": source_url, "title": source_title})
        prompt_blocks.append(
            f"SOURCE {len(prompt_blocks) + 1}\nTITLE: {source_title}\nURL: {source_url}\nTEXT:\n{truncated_content}\n"
        )

    if not prompt_blocks:
        return []

    prompt = (
        "Extract all luxury watches from the following sources. "
        "Return ONLY a JSON array. "
        "Each item must have keys: brand, model, reference_number, source_index. "
        "Use source_index to indicate which source the watch came from.\n\n"
        + "\n---\n".join(prompt_blocks)
    )

    gemini_text = _call_gemini(prompt=prompt, gemini_key=gemini_key, model=model)
    items = _extract_json_array(gemini_text or "")

    extracted: list[dict[str, Any]] = []
    for item in items:
        source_index = int(item.get("source_index", 1) or 1) - 1
        source_index = max(0, min(source_index, len(sources) - 1))
        source = sources[source_index]
        normalized = _normalize_item(item, source["url"], source["title"])
        # Only include items that have a brand, model, AND a reference number
        if normalized["brand"] and normalized["model"] and normalized["reference_number"]:
            extracted.append(normalized)

    return extracted


def unique_watches(items: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    seen = set()
    unique = []
    for item in items:
        key = (
            item.get("brand", "").lower(),
            item.get("model", "").lower(),
            item.get("reference_number") or "",
        )
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique
