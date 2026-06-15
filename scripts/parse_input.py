#!/usr/bin/env python3
"""
TypeForge - Input parser.
Accepts JSON string, JSON file, YAML file, GraphQL response, or URL.
Normalizes to structured field data for the inference engine.
"""

import json
import sys
import re
import argparse
from pathlib import Path
from typing import Any, Optional


# ============================================================
# Format detection
# ============================================================

def detect_input_format(input_str: str) -> str:
    """Detect input format: json_file, json_string, yaml_file, graphql, url."""
    s = input_str.strip()

    # URL
    if re.match(r"^https?://", s):
        return "url"

    # File path
    path = Path(s)
    if path.exists() and path.is_file():
        ext = path.suffix.lower()
        if ext in (".yaml", ".yml"):
            return "yaml_file"
        if ext == ".json":
            return "json_file"
        return "json_file"  # try as JSON

    # Inline JSON
    s_first = s[0] if s else ""
    if s_first in ("{", "["):
        try:
            json.loads(s)
            return "json_string"
        except json.JSONDecodeError:
            pass

    return "unknown"


# ============================================================
# Loaders
# ============================================================

def load_json_file(filepath: str) -> dict:
    """Load JSON from file."""
    with open(filepath, encoding="utf-8") as f:
        return json.load(f)


def load_json_string(s: str) -> dict:
    """Load JSON from string."""
    return json.loads(s)


def load_yaml_file(filepath: str) -> dict:
    """Load YAML from file (minimal YAML parser for simple cases)."""
    # Prefer PyYAML if available, otherwise use simple regex-based parser
    try:
        import yaml
        with open(filepath, encoding="utf-8") as f:
            return yaml.safe_load(f)
    except ImportError:
        pass

    # Fallback: convert basic YAML to JSON-compatible dict
    return _simple_yaml_parse(filepath)


def _simple_yaml_parse(filepath: str) -> dict:
    """Minimal YAML parser for basic key-value structures (no anchors, no complex types)."""
    with open(filepath, encoding="utf-8") as f:
        content = f.read()

    result = {}
    current_key = None
    current_value = ""

    for line in content.split("\n"):
        # Skip comments and empty
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # Top-level key: value
        if ":" in stripped and not stripped.startswith(" ") and not stripped.startswith("-"):
            parts = stripped.split(":", 1)
            key = parts[0].strip()
            value = parts[1].strip() if len(parts) > 1 else ""

            # Try parse value
            if value == "" or value.lower() == "null":
                result[key] = None
            elif value.lower() == "true":
                result[key] = True
            elif value.lower() == "false":
                result[key] = False
            else:
                try:
                    result[key] = int(value)
                except ValueError:
                    try:
                        result[key] = float(value)
                    except ValueError:
                        # Strip quotes
                        if (value.startswith('"') and value.endswith('"')) or \
                           (value.startswith("'") and value.endswith("'")):
                            result[key] = value[1:-1]
                        else:
                            result[key] = value

    return result


def load_url(url: str) -> dict:
    """Fetch JSON from URL."""
    import urllib.request
    import urllib.error

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "TypeForge/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        raise ValueError(f"Cannot fetch URL: {e}")
    except json.JSONDecodeError:
        raise ValueError("URL response is not valid JSON")


# ============================================================
# GraphQL response detection and normalization
# ============================================================

def is_graphql_response(data: dict) -> bool:
    """Check if data looks like a GraphQL response."""
    if not isinstance(data, dict):
        return False
    # GraphQL responses have a "data" key at top level, sometimes "errors"
    if "data" in data:
        inner = data["data"]
        if isinstance(inner, dict):
            # Check for __typename
            if "__typename" in inner:
                return True
            # Check first nested value for __typename
            for v in inner.values():
                if isinstance(v, dict) and "__typename" in v:
                    return True
                if isinstance(v, list) and v and isinstance(v[0], dict) and "__typename" in v[0]:
                    return True
    return False


def normalize_graphql_response(data: dict) -> dict:
    """Extract the actual data from a GraphQL response envelope."""
    if not isinstance(data, dict):
        return data

    # Standard: { "data": { ... } }
    if "data" in data and isinstance(data["data"], dict):
        return data["data"]

    return data


def strip_graphql_meta(data: Any) -> Any:
    """Remove __typename and other GraphQL metadata from output."""
    if isinstance(data, dict):
        return {k: strip_graphql_meta(v) for k, v in data.items() if k != "__typename"}
    if isinstance(data, list):
        return [strip_graphql_meta(item) for item in data]
    return data


# ============================================================
# Sample extraction
# ============================================================

def extract_samples(data: Any) -> list:
    """
    Extract samples from data for multi-sample analysis.
    - If data is a list, each element is a sample.
    - If data is a dict with an array value, that array becomes samples.
    - Otherwise, the single dict is the only sample.
    """
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        # Check if any value is a large array → use as samples
        for key, value in data.items():
            if isinstance(value, list) and len(value) >= 2:
                return value
        return [data]

    return [data]


def sample_summary(samples: list) -> dict:
    """Generate summary of extracted samples."""
    return {
        "sample_count": len(samples),
        "is_array": len(samples) > 1,
        "field_count": len(samples[0]) if samples and isinstance(samples[0], dict) else 0,
    }


# ============================================================
# CLI
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="TypeForge - Input parser and normalizer")
    parser.add_argument("input", help="Input source (file path, JSON string, URL)")
    parser.add_argument("--limit", type=int, default=100, help="Max samples to return")
    parser.add_argument("--normalize-only", action="store_true", help="Only normalize, don't summarize")

    args = parser.parse_args()

    # Detect and load
    fmt = detect_input_format(args.input)

    try:
        if fmt == "json_file":
            data = load_json_file(args.input)
        elif fmt == "json_string":
            data = load_json_string(args.input)
        elif fmt == "yaml_file":
            data = load_yaml_file(args.input)
        elif fmt == "url":
            data = load_url(args.input)
        else:
            print(f'Error: Cannot parse input "{args.input[:50]}..."', file=sys.stderr)
            print("Supported: JSON file, JSON string, YAML file, URL", file=sys.stderr)
            sys.exit(1)
    except Exception as e:
        print(f"Error loading input: {e}", file=sys.stderr)
        sys.exit(1)

    # Handle GraphQL
    is_gql = is_graphql_response(data)
    if is_gql:
        data = normalize_graphql_response(data)

    # Strip GraphQL meta
    data = strip_graphql_meta(data)

    # Extract samples
    samples = extract_samples(data)
    if len(samples) > args.limit:
        samples = samples[:args.limit]

    # Output summary
    summary = sample_summary(samples)
    summary["input_format"] = fmt
    summary["is_graphql"] = is_gql

    print(json.dumps({
        "summary": summary,
        "samples": samples,
    }, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
