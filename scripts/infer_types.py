#!/usr/bin/env python3
"""
TypeForge - TypeScript type inference engine.
Infers TS types from parsed JSON data with union detection, optional fields, and special format recognition.
"""

import json
import sys
import re
import argparse
from collections import defaultdict
from typing import Any, Optional


# ============================================================
# Special format detectors
# ============================================================

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
EMAIL_RE = re.compile(r"^[^@]+@[^@]+\.[^@]+$")
URL_RE = re.compile(r"^https?://")
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
BASE64_RE = re.compile(r"^[A-Za-z0-9+/]+=*$")


def detect_special_format(value: str) -> Optional[str]:
    """Detect special string formats."""
    if not isinstance(value, str) or len(value) < 4:
        return None
    if ISO_DATE_RE.match(value):
        return "ISO 8601 日期格式"
    if EMAIL_RE.match(value):
        return "邮箱格式"
    if URL_RE.match(value):
        return "URL 地址"
    if UUID_RE.match(value):
        return "UUID 格式"
    if len(value) > 40 and BASE64_RE.match(value):
        return "Base64 编码"
    return None


# ============================================================
# Type inference from values
# ============================================================

def get_primitive_type(value: Any) -> str:
    """Infer primitive TS type from a single value."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "number"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "any"


def merge_types(types: set) -> str:
    """Merge a set of type strings into a TS union type, with smart collapsing."""
    types = {t for t in types if t != "null"}

    if not types:
        return "unknown"

    # Collapse {number, int, float} → number
    has_number = "number" in types
    has_string = "string" in types
    has_boolean = "boolean" in types
    has_array = "array" in types
    has_object = "object" in types

    collapsed = set()
    if has_number:
        collapsed.add("number")
    if has_string:
        collapsed.add("string")
    if has_boolean:
        collapsed.add("boolean")
    if has_array:
        collapsed.add("array")
    if has_object:
        collapsed.add("object")

    # Remove collapsed from originals
    types -= {"number", "string", "boolean", "array", "object"}
    collapsed |= types

    if len(collapsed) == 1:
        return collapsed.pop()
    return " | ".join(sorted(collapsed))


# ============================================================
# Union type detection from string values
# ============================================================

# Patterns that indicate a string is NOT an enum value
NON_ENUM_PATTERNS = [
    re.compile(r"@"),           # email
    re.compile(r"^https?://"),  # URL
    re.compile(r"^\d{4}-\d{2}-\d{2}"),  # ISO date
    re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-", re.I),  # UUID
    re.compile(r"[^\x20-\x7e]"),  # non-ASCII (names, CJK, etc.)
]
NON_ENUM_MIN_LENGTH = 15  # strings longer than this are unlikely enum values
NON_ENUM_MAX_SPACES = 3  # strings with more than N spaces are sentences, not enums


def is_likely_enum_value(s: str) -> bool:
    """Check if a string looks like an enum value (short, no special chars, no spaces)."""
    if len(s) > NON_ENUM_MIN_LENGTH:
        return False
    if s.count(" ") > NON_ENUM_MAX_SPACES:
        return False
    for pat in NON_ENUM_PATTERNS:
        if pat.search(s):
            return False
    return True


def infer_string_union(values: set, total_samples: int = 0, max_union: int = 10) -> Optional[str]:
    """
    If all string values in a set are enumerable-like, return a union literal type.
    If more than max_union unique values, or values look like data (not enums), return None (use `string`).
    """
    str_values = {v for v in values if isinstance(v, str)}
    if not str_values:
        return None

    # Only treat as enum if ALL values look like enum values
    enum_like = [s for s in str_values if is_likely_enum_value(s)]
    if len(enum_like) < len(str_values):
        return None  # at least one is data-like, use string

    # If every sample has a unique value (no repetition), it's data, not enum
    # e.g. 2 samples with "Alice" and "Bob" → data; 100 samples with 3 statuses → enum
    # Only skip when values look like proper nouns (TitleCase) across all unique values
    if total_samples > 0 and len(str_values) == total_samples and total_samples < 5:
        # Check if all values are Title Case proper nouns
        title_case_count = sum(1 for s in str_values if s and s[0].isupper() and s[1:].islower())
        if title_case_count == len(str_values):
            return None

    if len(str_values) > max_union:
        return None

    return " | ".join(f'"{v}"' for v in sorted(str_values))


def is_likely_number_enum(values: set) -> bool:
    """Check if numbers look like enum/fixed values (range <= 10, no sequential pattern)."""
    if len(values) > 5:
        return False
    if len(values) <= 1:
        return True
    sorted_vals = sorted(values)
    # If values are sequential (1,2,3,4,5), they're likely IDs, not enums
    if sorted_vals[-1] - sorted_vals[0] == len(values) - 1:
        return False
    return True


def infer_number_union(values: set) -> Optional[str]:
    """If numbers are fixed values across samples, create literal types."""
    num_values = {v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)}
    if not num_values or not is_likely_number_enum(num_values):
        return None
    return " | ".join(str(v) for v in sorted(num_values))


# ============================================================
# Nested type name generation
# ============================================================

def to_pascal_case(snake_str: str) -> str:
    """Convert snake_case to PascalCase."""
    components = snake_str.replace("-", "_").split("_")
    return "".join(c.capitalize() for c in components if c)


def infer_type_name(field_name: str, parent_name: str = "", depth: int = 0) -> str:
    """Generate a meaningful type name from a field name."""
    name = to_pascal_case(field_name)

    # De-pluralize common patterns
    if name.endswith("ies") and len(name) > 4:
        name = name[:-3] + "y"
    elif name.endswith("ses") and len(name) > 4:
        name = name[:-2]
    elif name.endswith("s") and not name.endswith("ss") and len(name) > 2:
        name = name[:-1]

    if parent_name:
        name = parent_name + name

    return name


# ============================================================
# JSDoc comment generation
# ============================================================

COMMENT_PATTERNS = [
    (r"^id$", "唯一标识"),
    (r"^name$|^title$", "名称/标题"),
    (r"^description$|^desc$|^remark", "描述"),
    (r"^(created|updated|modified)_at$|^date$|^time$", "时间"),
    (r"^count$|^total$|^num$|^size$|^page$|^limit$|^offset$", "数量/分页"),
    (r"^is_|^has_|^can_|^should_", "布尔标志"),
    (r"^(error|err)_msg$|^message$", "消息"),
    (r"^(avatar|icon|image|img|photo|pic|thumbnail)", "图片 URL"),
    (r"^url$|^link$|^href$", "链接地址"),
    (r"^email$|^mail$", "邮箱"),
    (r"^phone$|^mobile$|^tel$", "电话"),
    (r"^address$|^addr$", "地址"),
    (r"^status$|^state$", "状态"),
    (r"^type$|^kind$|^category$", "类型/分类"),
    (r"^code$", "编码"),
    (r"^token$|^secret$|^key$", "密钥/令牌"),
    (r"^version$", "版本号"),
    (r"^priority$", "优先级"),
    (r"^color$|^colour$", "颜色"),
    (r"^sort$|^order$", "排序"),
    (r"^content$|^body$|^text$", "内容/正文"),
    (r"^price$|^amount$|^fee$|^cost$", "金额"),
    (r"^ratio$|^rate$|^percent$", "比率/百分比"),
]


def generate_jsdoc(field_name: str) -> str:
    """Generate JSDoc comment from field name patterns."""
    name_lower = field_name.lower()
    for pattern, desc in COMMENT_PATTERNS:
        if re.match(pattern, name_lower):
            return f"/** {desc} */"
    return ""


# ============================================================
# Main inference engine
# ============================================================

def infer_struct(
    samples: list,
    type_name: str = "RootType",
    depth: int = 0,
    max_depth: int = 5,
    options: dict = None,
) -> tuple:
    """
    Infer TypeScript type from one or more sample objects.
    Returns (type_name, fields, nested_types, warnings).
    
    fields: list of {name, ts_type, optional, nullable, jsdoc, special_format}
    nested_types: list of (type_name, fields, nested_types...) tuples (recursive)
    warnings: list of warning strings
    """
    options = options or {}
    strict = options.get("strict", False)
    generate_jsdocs = options.get("jsdoc", True)

    if not samples:
        return type_name, [], [], ["empty input"]

    if depth >= max_depth:
        return type_name, [], [], [f"嵌套深度超过 {max_depth} 层，类型截断"]

    # Collect all field instances across samples
    field_instances = defaultdict(list)  # field_name -> [(index, value)]
    for i, sample in enumerate(samples):
        if isinstance(sample, dict):
            for key, value in sample.items():
                field_instances[key].append((i, value))

    fields = []
    nested_types = []
    warnings = []

    for field_name, instances in sorted(field_instances.items()):
        values = [v for _, v in instances]
        seen_indices = len(instances)
        total_samples = len(samples)

        # Optional detection
        is_optional = seen_indices < total_samples
        has_null = any(v is None for v in values)
        non_null_values = [v for v in values if v is not None]
        is_nullable = has_null

        # Type inference
        type_classes = {get_primitive_type(v) for v in non_null_values} if non_null_values else set()

        ts_type = ""
        nested_struct = None
        special_format = None

        if not non_null_values:
            # All null or empty
            ts_type = "unknown"
            warnings.append(f"字段 '{field_name}' 所有值均为 null，无法推断类型")
        elif "object" in type_classes:
            # Object field → create nested type
            obj_values = [v for v in non_null_values if isinstance(v, dict)]
            nested_name = infer_type_name(field_name, type_name, depth)
            nested_name_clean, nested_fields, sub_nested, sub_warnings = infer_struct(
                obj_values, nested_name, depth + 1, max_depth, options
            )
            ts_type = nested_name_clean
            nested_struct = (nested_name_clean, nested_fields, sub_nested)
            nested_types.append(nested_struct)
            for nt in sub_nested:
                nested_types.append(nt)
            warnings.extend(sub_warnings)
        elif "array" in type_classes:
            # Array field
            arr_values = [v for v in non_null_values if isinstance(v, list)]
            element_values = []
            for arr in arr_values:
                for item in arr:
                    element_values.append(item)

            if not element_values:
                ts_type = "unknown[]"
                warnings.append(f"字段 '{field_name}' 是空数组，无法推断元素类型")
            else:
                elem_types = {get_primitive_type(v) for v in element_values}
                if "object" in elem_types:
                    obj_elems = [v for v in element_values if isinstance(v, dict)]
                    elem_name = infer_type_name(field_name, type_name, depth)
                    elem_name_clean, elem_fields, sub_nested, sub_warnings = infer_struct(
                        obj_elems, elem_name, depth + 1, max_depth, options
                    )
                    ts_type = f"{elem_name_clean}[]"
                    nested_types.append((elem_name_clean, elem_fields, sub_nested))
                    for nt in sub_nested:
                        nested_types.append(nt)
                    warnings.extend(sub_warnings)
                else:
                    if "string" in elem_types:
                        str_vals = {v for v in element_values if isinstance(v, str)}
                        union = infer_string_union(str_vals, total_samples=len(element_values))
                        if union:
                            ts_type = f"({union})[]"
                        else:
                            ts_type = "string[]"
                    elif "number" in elem_types:
                        ts_type = "number[]"
                    elif "boolean" in elem_types:
                        ts_type = "boolean[]"
                    else:
                        ts_type = "unknown[]"
        elif "string" in type_classes:
            str_values = {v for v in non_null_values if isinstance(v, str)}
            # Try union literal
            union = infer_string_union(str_values, total_samples=total_samples)
            if union:
                ts_type = union
            else:
                ts_type = "string"
            # Detect special format from first non-null string value
            first_str = next((v for v in non_null_values if isinstance(v, str)), None)
            if first_str:
                special_format = detect_special_format(first_str)
        elif "number" in type_classes:
            num_values = {v for v in non_null_values if isinstance(v, (int, float)) and not isinstance(v, bool)}
            num_union = infer_number_union(num_values)
            if num_union:
                ts_type = num_union
            else:
                ts_type = "number"
        elif "boolean" in type_classes:
            ts_type = "boolean"
        else:
            ts_type = "unknown"

        # Build field definition
        field_def = {
            "name": field_name,
            "ts_type": ts_type,
            "optional": is_optional,
            "nullable": is_nullable,
        }

        if generate_jsdocs:
            field_def["jsdoc"] = generate_jsdoc(field_name)
        if special_format:
            field_def["special_format"] = special_format

        fields.append(field_def)

    return type_name, fields, nested_types, warnings


# ============================================================
# Code generation
# ============================================================

def render_ts_type(name: str, fields: list, nested_list: list = None) -> str:
    """Render a single interface/type as TS code."""
    nested_list = nested_list or []
    lines = [f"interface {name} {{"]

    for f in fields:
        comment_parts = []
        if f.get("jsdoc"):
            comment_parts.append(f["jsdoc"])
        if f.get("special_format"):
            comment_parts.append(f["special_format"])

        ts_type = f["ts_type"]
        if f.get("optional"):
            name_str = f"{f['name']}?"
        else:
            name_str = f["name"]

        if f.get("nullable"):
            ts_type = f"{ts_type} | null"

        line = f"  {name_str}: {ts_type};"
        if comment_parts:
            line += f"  // {'; '.join(comment_parts)}"
        lines.append(line)

    lines.append("}")
    return "\n".join(lines)


def render_zod_schema(name: str, fields: list, nested_list: list = None) -> str:
    """Render Zod schema for a type."""
    nested_list = nested_list or []
    lines = [f"const {name}Schema = z.object({{"]

    for f in fields:
        field_name = f["name"]
        ts_type = f["ts_type"]
        lines.append(f"  {field_name}: ")

        # Map TS type to Zod method
        if ts_type == "string":
            lines.append("    z.string()")
        elif ts_type == "number":
            lines.append("    z.number()")
        elif ts_type == "boolean":
            lines.append("    z.boolean()")
        elif ts_type.endswith("[]"):
            elem = ts_type[:-2]
            if elem == "string":
                lines.append("    z.array(z.string())")
            elif elem == "number":
                lines.append("    z.array(z.number())")
            else:
                lines.append(f"    z.array({elem}Schema)")
        elif '"' in ts_type and "|" in ts_type:
            # String enum
            values = [v.strip().strip('"') for v in ts_type.split("|")]
            lines.append(f"    z.enum({json.dumps(values)})")
        elif "|" in ts_type:
            lines.append(f"    z.union([/* {ts_type} */])")
        else:
            # Nested object type
            lines.append(f"    {ts_type}Schema")

        # Modifiers
        modifiers = []
        if f.get("nullable"):
            modifiers.append(".nullable()")
        if f.get("optional"):
            modifiers.append(".optional()")

        suffix = "".join(modifiers) + ","
        # If it's the first line of a z.method(), indent under it
        lines[-1] = lines[-1] + suffix

    lines.append("})")
    return "\n".join(lines)


def render_all_types(root_name: str, fields: list, nested_types: list, options: dict) -> str:
    """Render complete TypeScript output with all nested types."""
    parts = []

    # Collect all types (root + nested)
    all_types = [(root_name, fields)]
    for nt in nested_types:
        all_types.append((nt[0], nt[1]))
        if len(nt) > 2:
            for sub_nt in nt[2]:
                all_types.append((sub_nt[0], sub_nt[1]))

    # Render TypeScript
    parts.append("// ===== TypeScript 类型定义 =====")
    parts.append("// TypeForge auto-generated\n")
    for type_name, type_fields in all_types:
        parts.append(render_ts_type(type_name, type_fields))
        parts.append("")

    # Render Zod if requested
    if options.get("zod", False):
        parts.append("// ===== Zod 校验 Schema =====")
        parts.append('import { z } from "zod";\n')
        for type_name, type_fields in all_types:
            parts.append(render_zod_schema(type_name, type_fields))
            parts.append("")

    return "\n".join(parts)


# ============================================================
# CLI
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="TypeForge - TypeScript type inference")
    parser.add_argument("input", help="JSON file path or JSON string to infer types from")
    parser.add_argument("--strict", action="store_true", help="Strict mode")
    parser.add_argument("--zod", action="store_true", help="Also generate Zod schema")
    parser.add_argument("--yup", action="store_true", help="Also generate Yup schema")
    parser.add_argument("--jsdoc", action="store_true", default=True, help="Generate JSDoc comments")
    parser.add_argument("--root-name", default="RootType", help="Root type name")
    parser.add_argument("--output", help="Output file path")

    args = parser.parse_args()

    # Load input
    data = None
    input_str = args.input.strip()

    # Try as file path first
    try:
        with open(input_str, encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        # Try as raw JSON string
        try:
            data = json.loads(input_str)
        except json.JSONDecodeError:
            print(f"Error: Cannot parse input as file or JSON string", file=sys.stderr)
            sys.exit(1)

    # Normalize to list of samples
    if isinstance(data, dict):
        samples = [data]
    elif isinstance(data, list):
        samples = data
    else:
        print(f"Error: Input must be JSON object or array", file=sys.stderr)
        sys.exit(1)

    options = {
        "strict": args.strict,
        "jsdoc": args.jsdoc,
        "zod": args.zod,
        "yup": args.yup,
    }

    # Infer types
    root_name, fields, nested_types, warnings = infer_struct(samples, args.root_name, options=options)

    # Generate output
    output = render_all_types(root_name, fields, nested_types, options)

    if warnings:
        print("// ===== 警告 =====")
        for w in warnings:
            print(f"// ⚠ {w}")
        print()

    print(output)

    # Summary
    all_type_count = 1 + len(nested_types)
    union_count = sum(1 for f in fields if '"' in str(f.get("ts_type", "")) and "|" in str(f.get("ts_type", "")))
    optional_count = sum(1 for f in fields if f.get("optional"))
    print(f"\n// --- 摘要 ---", file=sys.stderr)
    print(f"// 生成 {all_type_count} 个类型", file=sys.stderr)
    print(f"// 检测到 {union_count} 个联合类型", file=sys.stderr)
    print(f"// {optional_count} 个可选字段", file=sys.stderr)
    if warnings:
        print(f"// {len(warnings)} 个警告", file=sys.stderr)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)


if __name__ == "__main__":
    main()
