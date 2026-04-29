import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime


HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"}


def main():
    parser = argparse.ArgumentParser(description="Generate API docs from Laravel routes and code")
    parser.add_argument("--project-dir", default=os.getcwd())
    parser.add_argument("--output")
    parser.add_argument("--config")
    parser.add_argument("--route", action="append", default=[])
    parser.add_argument("--routes-file")
    parser.add_argument("--route-list-json")
    parser.add_argument("--path-match", action="append", default=[])
    parser.add_argument("--method")
    parser.add_argument("--use-artisan", action="store_true")
    parser.add_argument("--fetch-response", action="store_true")
    parser.add_argument("--target", default="auto")
    args = parser.parse_args()

    project_dir = os.path.abspath(args.project_dir)
    routes = load_routes(args, project_dir)
    config = load_optional_config(args, project_dir)
    docs = [build_api_doc(project_dir, route, config, args) for route in routes]
    result = {
        "ok": True,
        "source": "laravel-api-doc-generator",
        "project_dir": project_dir,
        "filters": {"path_match": args.path_match, "method": normalize_method(args.method)},
        "count": len(docs),
        "apis": docs,
        "doc_language": "zh-CN",
    }
    output = args.output or default_output_path(project_dir)
    write_json(output, result)
    print(json.dumps({"ok": True, "count": len(docs), "output": output}, ensure_ascii=False, indent=2))


def load_routes(args, project_dir):
    routes = []
    if args.route:
        routes.extend(parse_route_line(line) for line in args.route if line.strip())
    if args.routes_file:
        with open(resolve_path(project_dir, args.routes_file), "r", encoding="utf-8") as fh:
            routes.extend(parse_route_line(line) for line in fh if line.strip())
    if args.route_list_json:
        routes.extend(load_artisan_json(resolve_path(project_dir, args.route_list_json)))
    if args.use_artisan or (not routes and args.path_match):
        routes.extend(load_routes_from_artisan(project_dir))
    routes = [route for route in routes if route]
    routes = [route for route in routes if match_route(route, args.path_match, args.method)]
    if not routes:
        raise ValueError("No routes matched. Provide --route, --routes-file, --route-list-json, or --use-artisan.")
    return unique_routes(routes)


def load_routes_from_artisan(project_dir):
    command = ["php", "artisan", "route:list", "--json"]
    completed = subprocess.run(command, cwd=project_dir, check=True, capture_output=True, text=True)
    return load_artisan_json_text(completed.stdout)


def load_artisan_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return load_artisan_json_text(fh.read())


def load_artisan_json_text(text):
    payload = json.loads(text)
    routes = []
    for item in payload:
        methods = item.get("method") or item.get("methods") or ""
        uri = item.get("uri") or item.get("path")
        action = item.get("action") or item.get("handler")
        name = item.get("name") or ""
        for method in split_methods(methods):
            if method in {"HEAD"}:
                continue
            routes.append({"method": method, "path": normalize_path(uri), "action": action, "name": name})
    return routes


def parse_route_line(line):
    text = line.strip().strip("|").strip()
    if not text:
        return None
    text = re.sub(r"\s+", " ", text)
    if "Controller@" not in text and "\\" not in text:
        return None
    parts = text.split(" ")
    method_index = next((index for index, part in enumerate(parts) if normalize_method(part) in HTTP_METHODS or "|" in part), None)
    if method_index is None or method_index + 2 >= len(parts):
        raise ValueError(f"Unsupported route line: {line}")
    methods = split_methods(parts[method_index])
    path = None
    action = None
    name = ""
    for part in parts[method_index + 1:]:
        if part.startswith("App\\") or "Controller@" in part:
            action = part
            break
        if path is None and "/" in part:
            path = part
        elif path is not None and not name and part != "api":
            name = part
    if not path or not action:
        raise ValueError(f"Unsupported route line: {line}")
    return {"method": methods[0], "path": normalize_path(path), "action": action, "name": name}


def split_methods(value):
    if isinstance(value, list):
        items = value
    else:
        items = re.split(r"[|,]", str(value or ""))
    return [normalize_method(item) for item in items if normalize_method(item) in HTTP_METHODS]


def normalize_method(value):
    return str(value or "").strip().upper()


def normalize_path(value):
    path = str(value or "/").strip()
    if not path.startswith("/"):
        path = "/" + path
    return re.sub(r"/+", "/", path)


def match_route(route, path_matches, method):
    expected_method = normalize_method(method)
    if expected_method and route["method"] != expected_method:
        return False
    if not path_matches:
        return True
    return any(item in route["path"] for item in path_matches)


def unique_routes(routes):
    seen = set()
    output = []
    for route in routes:
        key = (route["method"], route["path"], route["action"])
        if key in seen:
            continue
        seen.add(key)
        output.append(route)
    return output


def build_api_doc(project_dir, route, config, args):
    warnings = []
    controller = resolve_controller(route["action"])
    controller_file = fqcn_to_path(project_dir, controller["class"])
    request_doc = {"type": "object", "fields": {}, "required": [], "description": "请求参数"}
    response_doc = {"status": "unknown", "body": None, "description": "返回参数"}
    if not os.path.exists(controller_file):
        warnings.append(f"未找到控制器文件: {controller_file}")
    else:
        file_text = read_text(controller_file)
        namespace = extract_namespace(file_text)
        uses = extract_use_map(file_text)
        method_source = extract_method_source(file_text, controller["method"])
        if not method_source:
            warnings.append(f"未找到控制器方法: {controller['method']}")
        else:
            request_doc, request_warnings = build_request_doc(project_dir, method_source, namespace, uses, route)
            warnings.extend(request_warnings)
            response_doc, response_warnings = build_response_doc(route, request_doc, method_source, config, args)
            warnings.extend(response_warnings)
    return {
        "name": route.get("name") or build_name(route),
        "method": route["method"],
        "path": route["path"],
        "action": route["action"],
        "controller": {"class": controller["class"], "method": controller["method"], "file": controller_file},
        "request": request_doc,
        "response": response_doc,
        "warnings": warnings,
    }


def build_request_doc(project_dir, method_source, namespace, uses, route=None):
    warnings = []
    field_sources = extract_request_field_sources(method_source)
    accessed_fields = set(field_sources.keys())
    signature = extract_function_signature(method_source)
    query_doc, query_warnings = build_query_builder_request_doc(project_dir, signature, namespace, uses)
    warnings.extend(query_warnings)
    pagination_doc = build_pagination_request_doc(method_source)
    request_class = find_form_request_class(signature, namespace, uses)
    if request_class:
        request_file = fqcn_to_path(project_dir, request_class)
        if os.path.exists(request_file):
            request_text = read_text(request_file)
            rules_array = extract_rules_array(request_text)
            if rules_array:
                try:
                    request_body = build_request_body_doc(parse_php_value(rules_array), accessed_fields, field_sources)
                    request_body = merge_request_docs(request_body, query_doc, pagination_doc)
                    request_body["source"] = {"type": "form_request", "class": request_class, "file": request_file}
                    request_body["source_label"] = {"type": "表单请求验证器", "class": request_class, "file": request_file}
                    request_body["used_fields"] = sorted(accessed_fields)
                    return request_body, warnings
                except ValueError as exc:
                    warnings.append(f"无法完整解析 FormRequest 规则: {request_class}: {exc}")
            warnings.append(f"无法解析 FormRequest 的 rules(): {request_class}")
        else:
            warnings.append(f"未找到 FormRequest 文件: {request_file}")
    inline_rules = extract_inline_validate_array(method_source)
    if inline_rules:
        try:
            request_body = build_request_body_doc(parse_php_value(inline_rules), accessed_fields, field_sources)
            request_body = merge_request_docs(request_body, query_doc, pagination_doc)
            request_body["source"] = {"type": "inline_validate"}
            request_body["source_label"] = {"type": "控制器内联验证"}
            request_body["used_fields"] = sorted(accessed_fields)
            return request_body, warnings
        except ValueError as exc:
            warnings.append(f"无法完整解析控制器内联 validate 规则: {exc}")
    request_body = {
        "type": "object",
        "fields": {},
        "required": [],
        "source": {"type": "unknown"},
        "source_label": {"type": "未知"},
        "description": "未识别到请求参数定义",
        "used_fields": sorted(accessed_fields),
        "field_sources": field_sources,
    }
    request_body = merge_request_docs(request_body, query_doc, pagination_doc)
    if request_body.get("fields"):
        request_body["description"] = "根据控制器方法、分页调用和 QueryBuilder 自动识别请求参数"
    return request_body, warnings


def build_response_doc(route, request_doc, method_source, config, args):
    if args.fetch_response:
        live_response, live_warnings = fetch_live_response(route, request_doc, config, args.target)
        if live_response is not None:
            return live_response, live_warnings
        if live_warnings:
            static_response, static_warnings = build_static_response_doc(method_source, request_doc)
            return static_response, live_warnings + static_warnings
    return build_static_response_doc(method_source, request_doc)


def build_static_response_doc(method_source, request_doc=None):
    warnings = []
    collection_response = build_paginated_collection_response(method_source, request_doc or {})
    if collection_response:
        return collection_response, warnings
    body_expr = extract_response_expression(method_source)
    if not body_expr:
        return {"status": "unknown", "body": None, "description": "未能静态推断返回结构"}, ["无法从控制器方法中推断 JSON 返回体"]
    try:
        body = parse_php_value(body_expr)
    except ValueError as exc:
        warnings.append(str(exc))
        body = body_expr.strip()
    return {"status": "static", "body": body, "description": "根据控制器静态分析生成"}, warnings


def build_query_builder_request_doc(project_dir, signature, namespace, uses):
    docs = []
    warnings = []
    for query_class in find_query_builder_classes(signature, namespace, uses):
        query_file = fqcn_to_path(project_dir, query_class)
        if not os.path.exists(query_file):
            warnings.append(f"未找到 QueryBuilder 文件: {query_file}")
            continue
        query_text = read_text(query_file)
        doc = parse_query_builder_doc(query_text, query_class, query_file)
        if doc.get("fields"):
            docs.append(doc)
    if not docs:
        return empty_request_doc(), warnings
    merged = empty_request_doc()
    merged["description"] = "根据 QueryBuilder 解析可传查询参数"
    merged["query_builders"] = []
    for doc in docs:
        merged = merge_request_docs(merged, doc)
        merged["query_builders"].extend(doc.get("query_builders") or [])
    return merged, warnings


def find_query_builder_classes(signature, namespace, uses):
    classes = []
    params = re.findall(r"([A-Za-z_\\\\][A-Za-z0-9_\\\\]*)\s+\$[A-Za-z_][A-Za-z0-9_]*", signature or "")
    for param_type in params:
        fqcn = resolve_class_name(param_type, namespace, uses)
        if fqcn.endswith("Query") or fqcn.endswith("QueryBuilder"):
            classes.append(fqcn)
    return classes


def parse_query_builder_doc(query_text, query_class, query_file):
    doc = empty_request_doc()
    doc["description"] = f"根据 {query_class} 解析可传查询参数"
    doc["query_builders"] = [{"class": query_class, "file": query_file}]
    for item in parse_allowed_filters(query_text):
        name = f"filter[{item['name']}]"
        doc["fields"][name] = {
            "type": item.get("type") or infer_query_filter_type(item["name"]),
            "label": item.get("label") or infer_field_label(item["name"]),
            "example": build_query_filter_example(item["name"]),
            "param_from": "query",
            "description": item.get("description") or f"来自 QueryBuilder allowedFilters({item['kind']})",
        }
        doc["field_sources"][name] = "query"
    sorts = parse_allowed_sorts(query_text)
    default_sort = parse_default_sort(query_text)
    if sorts or default_sort:
        doc["fields"]["sort"] = {
            "type": "string",
            "label": "排序",
            "example": default_sort or (f"-{sorts[0]}" if sorts else "-id"),
            "default": default_sort,
            "param_from": "query",
            "description": build_sort_description(sorts, default_sort),
        }
        doc["field_sources"]["sort"] = "query"
    appends = parse_allowed_appends(query_text)
    if appends:
        doc["fields"]["append"] = {
            "type": "string",
            "label": "追加字段",
            "example": ",".join(appends),
            "param_from": "query",
            "description": f"来自 QueryBuilder allowedAppends。支持: {', '.join(appends)}",
        }
        doc["field_sources"]["append"] = "query"
        doc["allowed_appends"] = appends
    return doc


def parse_allowed_filters(text):
    expr = extract_method_call_argument(text, "allowedFilters")
    if not expr:
        return []
    values = parse_php_array_items_raw(expr)
    if not values:
        return []
    output = []
    for raw in values:
        item = parse_allowed_filter_item(raw)
        if item:
            output.append(item)
    return unique_named_items(output)


def parse_allowed_filter_item(raw):
    text = str(raw)
    scalar = normalize_raw_php_scalar(text)
    scope = re.search(r"AllowedFilter::scope\(\s*['\"]([^'\"]+)['\"]", text)
    if scope:
        return {"name": scope.group(1), "kind": "scope"}
    exact = re.search(r"AllowedFilter::exact\(\s*['\"]([^'\"]+)['\"](?:\s*,\s*['\"]([^'\"]+)['\"])?", text)
    if exact:
        return {"name": exact.group(1), "kind": "exact", "type": infer_query_filter_type(exact.group(1)), "label": infer_field_label(exact.group(1))}
    partial = re.search(r"AllowedFilter::partial\(\s*['\"]([^'\"]+)['\"]", text)
    if partial:
        return {"name": partial.group(1), "kind": "partial"}
    if re.fullmatch(r"[A-Za-z0-9_.-]+", scalar):
        return {"name": scalar, "kind": "field"}
    return None


def parse_allowed_sorts(text):
    expr = extract_method_call_argument(text, "allowedSorts")
    if not expr:
        return []
    values = parse_php_array_items_raw(expr)
    if not values:
        return []
    output = []
    for raw in values:
        raw_text = str(raw)
        scalar = normalize_raw_php_scalar(raw_text)
        field = re.search(r"AllowedSort::field\(\s*['\"]([^'\"]+)['\"]", raw_text)
        if field:
            output.append(field.group(1))
        elif re.fullmatch(r"[A-Za-z0-9_.-]+", scalar):
            output.append(scalar)
    return unique_list(output)


def parse_allowed_appends(text):
    expr = extract_method_call_argument(text, "allowedAppends")
    if not expr:
        return []
    values = parse_php_array_items_raw(expr)
    return unique_list(normalize_raw_php_scalar(item) for item in values if normalize_raw_php_scalar(item))


def parse_default_sort(text):
    match = re.search(r"->\s*defaultSort\s*\(\s*['\"]([^'\"]+)['\"]", text)
    return match.group(1) if match else None


def build_pagination_request_doc(method_source):
    doc = empty_request_doc()
    page_size = extract_page_size_default(method_source)
    if page_size is None:
        return doc
    doc["description"] = "根据 Laravel paginate(page_size) 解析分页参数"
    doc["fields"]["page"] = {
        "type": "integer",
        "label": "页码",
        "example": 1,
        "default": 1,
        "param_from": "query",
        "description": "Laravel 分页页码；检测到 page_size 时自动补充。",
    }
    doc["fields"]["page_size"] = {
        "type": "integer",
        "label": "每页数量",
        "example": page_size,
        "default": page_size,
        "param_from": "query",
        "description": f"每页数量，默认 {page_size}。",
    }
    doc["field_sources"].update({"page": "query", "page_size": "query"})
    return doc


def extract_page_size_default(method_source):
    patterns = [
        r"paginate\s*\(\s*\$request->input\(\s*['\"]page_size['\"]\s*,\s*(\d+)\s*\)",
        r"paginate\s*\(\s*\$request->get\(\s*['\"]page_size['\"]\s*,\s*(\d+)\s*\)",
        r"paginate\s*\(\s*\$request->query\(\s*['\"]page_size['\"]\s*,\s*(\d+)\s*\)",
    ]
    for pattern in patterns:
        match = re.search(pattern, method_source)
        if match:
            return int(match.group(1))
    if re.search(r"paginate\s*\(\s*\$[A-Za-z_][A-Za-z0-9_]*\s*\)", method_source) and "page_size" in method_source:
        default = re.search(r"pageSize\s*=\s*\(int\)\s*\$request->input\(\s*['\"]page_size['\"]\s*,\s*(\d+)\s*\)", method_source)
        if default:
            return int(default.group(1))
    return None


def merge_request_docs(base, *docs):
    output = dict(base or empty_request_doc())
    output.setdefault("fields", {})
    output.setdefault("required", [])
    output.setdefault("field_sources", {})
    output.setdefault("field_labels", {})
    for doc in docs:
        if not doc:
            continue
        for name, definition in (doc.get("fields") or {}).items():
            output["fields"][name] = definition
            if definition.get("label"):
                output["field_labels"][name] = definition["label"]
            if definition.get("param_from"):
                output["field_sources"][name] = definition["param_from"]
        output["required"] = unique_list(list(output.get("required") or []) + list(doc.get("required") or []))
        output["field_sources"].update(doc.get("field_sources") or {})
        output["field_labels"].update(doc.get("field_labels") or {})
        for key in ["query_builders", "allowed_appends"]:
            if doc.get(key):
                output[key] = unique_list(list(output.get(key) or []) + list(doc.get(key) or []))
    return output


def empty_request_doc():
    return {"type": "object", "fields": {}, "required": [], "field_labels": {}, "field_sources": {}}


def extract_method_call_argument(text, method_name):
    match = re.search(rf"->\s*{re.escape(method_name)}\s*\(", text)
    if not match:
        return None
    expr = extract_balanced(text, match.end() - 1, "(", ")")
    if not expr:
        return None
    parts = split_top_level_items(expr[1:-1], ",")
    return parts[0].strip() if parts else None


def parse_php_array_items_raw(expr):
    value = str(expr or "").strip()
    if value.startswith("[") and value.endswith("]"):
        return split_top_level_items(value[1:-1])
    if value.startswith("array(") and value.endswith(")"):
        return split_top_level_items(value[6:-1])
    return []


def normalize_raw_php_scalar(value):
    text = str(value or "").strip()
    if (text.startswith("'") and text.endswith("'")) or (text.startswith('"') and text.endswith('"')):
        return strip_quotes(text)
    return text


def infer_query_filter_type(name):
    if name in {"id", "ID"} or name.endswith("_id") or name.endswith("_count"):
        return "integer"
    if name in {"enabled", "active", "is_code", "auto_coupon"}:
        return "boolean" if name != "auto_coupon" else "string"
    return "string"


def build_query_filter_example(name):
    if name in {"id", "ID"} or name.endswith("_id"):
        return 1
    if name in {"enabled", "active"}:
        return True
    if name == "is_code":
        return False
    if name == "auto_coupon":
        return "yes"
    if name == "state_type":
        return "processing"
    if name == "adjustment_type":
        return "percentage"
    if name == "filter_type":
        return "all"
    if name == "title":
        return "自动折扣活动"
    if name == "search":
        return "自动折扣"
    return f"sample_{name}"


def build_sort_description(sorts, default_sort):
    parts = []
    if default_sort:
        parts.append(f"默认排序: {default_sort}")
    if sorts:
        parts.append(f"支持字段: {', '.join(sorts)}")
    parts.append("前缀 - 表示倒序。")
    return "；".join(parts)


def build_paginated_collection_response(method_source, request_doc):
    if "paginate(" not in method_source:
        return None
    selected = extract_selected_fields(method_source)
    if not selected:
        return None
    appends = request_doc.get("allowed_appends") or []
    fields = unique_list(selected + appends)
    sample = {name: build_response_field_example(name) for name in fields}
    return {
        "status": "static",
        "body": {
            "data": [sample],
            "links": {"first": "https://example.com?page=1", "last": "https://example.com?page=1", "prev": None, "next": None},
            "meta": {"current_page": 1, "from": 1, "last_page": 1, "per_page": extract_page_size_default(method_source) or 25, "to": 1, "total": 1},
        },
        "description": "根据 ResourceCollection、select 字段和 Laravel 分页静态生成",
    }


def extract_selected_fields(method_source):
    variables = {}
    for variable_match in re.finditer(r"\$([A-Za-z_][A-Za-z0-9_]*)\s*=\s*\[", method_source):
        name = variable_match.group(1)
        array_expr = extract_balanced(method_source, variable_match.end() - 1, "[", "]")
        if array_expr:
            try:
                value = parse_php_value(array_expr)
                if isinstance(value, list):
                    variables[name] = [str(item) for item in value]
            except ValueError:
                pass
    select_match = re.search(r"->select\(\s*\$([A-Za-z_][A-Za-z0-9_]*)\s*\)", method_source)
    if select_match and select_match.group(1) in variables:
        return variables[select_match.group(1)]
    return []


def build_response_field_example(name):
    if name in {"id", "usage_counts", "usage_limit", "product_count"}:
        return 1 if name != "usage_limit" else None
    if name in {"enabled", "combining", "no_expiration", "filter_targets"}:
        return False if name in {"combining", "no_expiration", "filter_targets"} else True
    if name in {"conditions", "adjustments"}:
        return []
    if name == "filters":
        return {"filter_type": "all", "filter_operator": "all"}
    if name in {"starts_at", "ends_at", "created_at", "updated_at"}:
        return "2026-01-01 00:00:00"
    if name == "discount_type":
        return "bulk_discount"
    if name == "discount_class":
        return "product"
    if name == "adjustment_type":
        return "percentage"
    if name == "active":
        return "processing"
    if name == "title":
        return "自动折扣活动"
    if name == "description":
        return "自动折扣说明"
    return f"sample_{name}"


def unique_named_items(items):
    seen = set()
    output = []
    for item in items:
        name = item.get("name")
        if not name or name in seen:
            continue
        seen.add(name)
        output.append(item)
    return output


def unique_list(values):
    seen = set()
    output = []
    for value in values:
        marker = json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, (dict, list)) else value
        if marker in seen:
            continue
        seen.add(marker)
        output.append(value)
    return output


def extract_response_expression(method_source):
    patterns = [
        r"return\s+response\s*\(\)\s*->\s*json\s*\(",
        r"return\s+new\s+JsonResponse\s*\(",
        r"return\s+(?:ApiResponse::\w+|Result::\w+|Response::\w+)\s*\(",
        r"return\s+\[",
    ]
    for pattern in patterns:
        match = re.search(pattern, method_source)
        if not match:
            continue
        open_char = "[" if pattern.endswith(r"\[") else "("
        start = match.end() - 1
        expr = extract_balanced(method_source, start, open_char, "]" if open_char == "[" else ")")
        if expr:
            if open_char == "(":
                first_arg = split_top_level_items(expr[1:-1], ",")
                if first_arg:
                    return first_arg[0].strip()
            else:
                return expr
    return None


def build_request_body_doc(rules, accessed_fields=None, field_sources=None):
    fields = {}
    required = []
    field_sources = field_sources or {}
    if not isinstance(rules, dict):
        return {"type": "object", "fields": fields, "required": required, "field_labels": {}, "field_sources": field_sources}
    filtered_rules = filter_rules_by_access(rules, accessed_fields)
    for name, rule_def in filtered_rules.items():
        tokens = normalize_rule_tokens(rule_def)
        field_type = infer_field_type(tokens)
        fields[name] = {
            "type": field_type,
            "rules": tokens,
            "example": build_example(field_type, name, tokens),
            "label": infer_field_label(name),
        }
        if field_sources.get(name):
            fields[name]["param_from"] = field_sources[name]
        if "required" in tokens:
            required.append(name)
    return {
        "type": "object",
        "fields": fields,
        "required": required,
        "field_labels": {name: infer_field_label(name) for name in fields},
        "field_sources": {name: field_sources[name] for name in fields if field_sources.get(name)},
    }


def filter_rules_by_access(rules, accessed_fields):
    if not accessed_fields:
        return rules
    matched = {}
    for name, rule in rules.items():
        if name in accessed_fields:
            matched[name] = rule
            continue
        if any(name.startswith(f"{field}.") or field.startswith(f"{name}.") for field in accessed_fields):
            matched[name] = rule
    return matched or rules


def extract_request_fields_from_action(method_source):
    return set(extract_request_field_sources(method_source).keys())


def extract_request_field_sources(method_source):
    field_sources = {}
    source_patterns = [
        ("body", r"->input\(\s*['\"]([^'\"]+)['\"]"),
        ("query", r"->get\(\s*['\"]([^'\"]+)['\"]"),
        ("body", r"->post\(\s*['\"]([^'\"]+)['\"]"),
        ("query", r"->query\(\s*['\"]([^'\"]+)['\"]"),
        ("path", r"->route\(\s*['\"]([^'\"]+)['\"]"),
        ("body", r"->boolean\(\s*['\"]([^'\"]+)['\"]"),
        ("body", r"->integer\(\s*['\"]([^'\"]+)['\"]"),
        ("body", r"->string\(\s*['\"]([^'\"]+)['\"]"),
        ("body", r"->date\(\s*['\"]([^'\"]+)['\"]"),
        ("body", r"->file\(\s*['\"]([^'\"]+)['\"]"),
        ("body", r"->has\(\s*['\"]([^'\"]+)['\"]"),
        ("body", r"->filled\(\s*['\"]([^'\"]+)['\"]"),
    ]
    for source, pattern in source_patterns:
        for field in re.findall(pattern, method_source):
            register_field_source(field_sources, field, source)
    for field in extract_fields_from_array_accessor(method_source, "only"):
        register_field_source(field_sources, field, "body")
    for field in extract_fields_from_array_accessor(method_source, "except"):
        register_field_source(field_sources, field, "body")
    return {field: source for field, source in field_sources.items() if field and not field.startswith("$")}


def register_field_source(field_sources, field, source):
    if not field or field.startswith("$"):
        return
    current = field_sources.get(field)
    priorities = {"path": 3, "query": 2, "body": 1}
    if current is None or priorities.get(source, 0) > priorities.get(current, 0):
        field_sources[field] = source


def extract_fields_from_array_accessor(method_source, method_name):
    output = set()
    for match in re.finditer(rf"->(?:safe\(\)->)?{method_name}\s*\(", method_source):
        expr = extract_balanced(method_source, match.end() - 1, "(", ")")
        if not expr:
            continue
        parts = split_top_level_items(expr[1:-1], ",")
        if not parts:
            continue
        first_arg = parts[0].strip()
        if not first_arg.startswith("["):
            continue
        try:
            values = parse_php_value(first_arg)
        except ValueError:
            continue
        if isinstance(values, list):
            output.update(str(item) for item in values)
    return output


def normalize_rule_tokens(rule_def):
    if isinstance(rule_def, str):
        return [item.strip() for item in rule_def.split("|") if item.strip()]
    if isinstance(rule_def, list):
        output = []
        for item in rule_def:
            if isinstance(item, str):
                output.extend(part.strip() for part in item.split("|") if part.strip())
            elif isinstance(item, dict):
                output.extend(item.keys())
            else:
                output.append(str(item))
        return output
    if isinstance(rule_def, dict):
        return list(rule_def.keys())
    return [str(rule_def)]


def infer_field_type(tokens):
    ordered = [
        ("integer", {"integer"}),
        ("number", {"numeric", "decimal"}),
        ("boolean", {"boolean"}),
        ("array", {"array"}),
        ("file", {"file", "image"}),
        ("string", {"string", "email", "date", "uuid"}),
    ]
    for field_type, markers in ordered:
        if any(token.split(":")[0] in markers for token in tokens):
            return field_type
    return "string"


def build_example(field_type, name, tokens):
    if field_type == "integer":
        return 1
    if field_type == "number":
        return 9.99
    if field_type == "boolean":
        return True
    if field_type == "array":
        return []
    if field_type == "file":
        return f"{name}.png"
    if any(token.startswith("email") for token in tokens):
        return "demo@example.com"
    if any(token.startswith("date") for token in tokens):
        return "2026-01-01"
    return f"sample_{name}"


def fetch_live_response(route, request_doc, config, target_name):
    if not config:
        return None, ["缺少配置文件，无法发起真实接口请求"]
    resolved_target_name = resolve_target_name(route, config, target_name)
    target, base_url = resolve_target_config(config, resolved_target_name)
    if not base_url:
        return None, [f"缺少 targets.{resolved_target_name}.base_url 或 base_url，无法发起真实接口请求"]
    request_data = build_live_request(route, request_doc)
    url = join_url(base_url, request_data["path"])
    if request_data["query"]:
        url = f"{url}?{urllib.parse.urlencode(request_data['query'], doseq=True)}"
    headers = {"Accept": "application/json"}
    headers.update(target.get("headers", {}))
    auth_type = resolve_route_auth_type(route, config)
    headers.update(build_auth_headers(config, auth_type))
    payload = None
    if route["method"] not in {"GET", "DELETE"}:
        payload = json.dumps(request_data["body"], ensure_ascii=False).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=payload, headers=headers, method=route["method"])
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            text = resp.read().decode("utf-8", errors="replace")
            return {
                "status": "live",
                "body": try_json(text) if try_json(text) is not None else text,
                "http_status": resp.status,
                "request": {
                    "url": url,
                    "method": route["method"],
                    "headers": redact_headers(headers),
                    "body": request_data["body"],
                    "query": request_data["query"],
                    "target": resolved_target_name,
                    "auth_type": auth_type,
                },
                "description": "通过真实接口调用生成",
            }, []
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", errors="replace")
        warning = f"真实接口调用失败，HTTP {exc.code}"
        return {
            "status": "live_error",
            "body": try_json(text) if try_json(text) is not None else text,
            "http_status": exc.code,
            "request": {
                "url": url,
                "method": route["method"],
                "headers": redact_headers(headers),
                "body": request_data["body"],
                "query": request_data["query"],
                "target": resolved_target_name,
                "auth_type": auth_type,
            },
            "description": warning,
        }, [warning]
    except urllib.error.URLError as exc:
        return None, [f"真实接口调用失败: {exc.reason}"]


def build_live_request(route, request_doc):
    path = route["path"]
    body = {}
    query = {}
    path_params = extract_path_parameters(path)
    for path_param in path_params:
        path = path.replace("{" + path_param + "}", urllib.parse.quote(str(derive_path_parameter_example(path_param, request_doc)), safe=""))
    for name, field in request_doc.get("fields", {}).items():
        if name in path_params:
            continue
        example = field.get("example")
        if route["method"] in {"GET", "DELETE"}:
            query[name] = example
        else:
            body[name] = example
    return {"path": path, "body": body, "query": query}


def extract_path_parameters(path):
    return re.findall(r"\{([^}]+)\}", path or "")


def derive_path_parameter_example(name, request_doc):
    field = request_doc.get("fields", {}).get(name, {})
    example = field.get("example")
    if example is not None:
        return example
    return 1 if name == "id" or name.endswith("_id") else f"sample_{name}"


def find_form_request_class(signature, namespace, uses):
    params = re.findall(r"([A-Za-z_\\\\][A-Za-z0-9_\\\\]*)\s+\$[A-Za-z_][A-Za-z0-9_]*", signature or "")
    for param_type in params:
        fqcn = resolve_class_name(param_type, namespace, uses)
        if fqcn.endswith("Request"):
            return fqcn
    return None


def extract_function_signature(method_source):
    match = re.search(r"function\s+\w+\s*\((.*?)\)", method_source, re.S)
    return match.group(1) if match else ""


def extract_rules_array(request_text):
    rules_method = extract_method_source(request_text, "rules")
    if not rules_method:
        return None
    return extract_return_array(rules_method)


def extract_inline_validate_array(method_source):
    match = re.search(r"->validate\s*\(", method_source)
    if not match:
        return None
    expr = extract_balanced(method_source, match.end() - 1, "(", ")")
    if not expr:
        return None
    parts = split_top_level_items(expr[1:-1], ",")
    return parts[0].strip() if parts else None


def extract_return_array(method_source):
    match = re.search(r"return\s+\[", method_source)
    if not match:
        return None
    return extract_balanced(method_source, match.end() - 1, "[", "]")


def extract_namespace(text):
    match = re.search(r"namespace\s+([^;]+);", text)
    return match.group(1).strip() if match else ""


def extract_use_map(text):
    output = {}
    for alias, fqcn in re.findall(r"use\s+([^;]+?)(?:\s+as\s+([A-Za-z_][A-Za-z0-9_]*))?;", text):
        raw = alias.strip()
        name = fqcn or raw.split("\\")[-1]
        output[name] = raw
    return output


def resolve_class_name(name, namespace, uses):
    if name.startswith("\\"):
        return name.lstrip("\\")
    if "\\" in name:
        root = name.split("\\")[0]
        if root in uses:
            return name.replace(root, uses[root], 1)
        return name
    if name in uses:
        return uses[name]
    return f"{namespace}\\{name}" if namespace else name


def resolve_controller(action):
    cleaned = action.strip()
    if cleaned.startswith("\\"):
        cleaned = cleaned[1:]
    class_name, method = cleaned.split("@", 1)
    if not class_name.startswith("App\\"):
        class_name = "App\\Http\\Controllers\\" + class_name.lstrip("\\")
    return {"class": class_name, "method": method}


def fqcn_to_path(project_dir, fqcn):
    if fqcn.startswith("App\\"):
        relative = fqcn.replace("App\\", "app\\", 1)
    else:
        relative = fqcn
    return os.path.normpath(os.path.join(project_dir, relative.replace("\\", os.sep) + ".php"))


def extract_method_source(file_text, method_name):
    match = re.search(rf"function\s+{re.escape(method_name)}\s*\(", file_text)
    if not match:
        return None
    brace_index = file_text.find("{", match.start())
    if brace_index == -1:
        return None
    body = extract_balanced(file_text, brace_index, "{", "}")
    if not body:
        return None
    return file_text[match.start(): brace_index] + body


def extract_balanced(text, start_index, open_char, close_char):
    if start_index >= len(text) or text[start_index] != open_char:
        return None
    depth = 0
    in_string = None
    escape = False
    for index in range(start_index, len(text)):
        char = text[index]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == in_string:
                in_string = None
            continue
        if char in {"'", '"'}:
            in_string = char
            continue
        if char == open_char:
            depth += 1
        elif char == close_char:
            depth -= 1
            if depth == 0:
                return text[start_index:index + 1]
    return None


def split_top_level_items(text, delimiter=","):
    items = []
    start = 0
    stack = []
    in_string = None
    escape = False
    pairs = {"[": "]", "(": ")", "{": "}"}
    closers = set(pairs.values())
    for index, char in enumerate(text):
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == in_string:
                in_string = None
            continue
        if char in {"'", '"'}:
            in_string = char
            continue
        if char in pairs:
            stack.append(pairs[char])
            continue
        if char in closers and stack and char == stack[-1]:
            stack.pop()
            continue
        if char == delimiter and not stack:
            items.append(text[start:index].strip())
            start = index + 1
    tail = text[start:].strip()
    if tail:
        items.append(tail)
    return items


def parse_php_value(expr):
    value = expr.strip()
    if value.startswith("[") and value.endswith("]"):
        return parse_php_array(value[1:-1])
    if value.startswith("'") or value.startswith('"'):
        return strip_quotes(value)
    if value in {"true", "false"}:
        return value == "true"
    if value == "null":
        return None
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    if re.fullmatch(r"-?\d+\.\d+", value):
        return float(value)
    if value.startswith("$"):
        return value
    if value.startswith("array(") and value.endswith(")"):
        return parse_php_array(value[6:-1])
    raise ValueError(f"Unsupported PHP expression: {expr.strip()}")


def parse_php_array(content):
    items = split_top_level_items(content)
    pairs = []
    values = []
    is_dict = False
    for item in items:
        arrow = find_top_level_arrow(item)
        if arrow != -1:
            is_dict = True
            key_expr = item[:arrow].strip()
            value_expr = item[arrow + 2:].strip()
            pairs.append((parse_php_key(key_expr), parse_php_value(value_expr)))
        else:
            values.append(parse_php_value(item))
    if is_dict:
        output = {}
        for key, value in pairs:
            output[key] = value
        if values:
            for index, value in enumerate(values):
                output[str(index)] = value
        return output
    return values


def find_top_level_arrow(text):
    stack = []
    in_string = None
    escape = False
    pairs = {"[": "]", "(": ")", "{": "}"}
    closers = set(pairs.values())
    for index, char in enumerate(text):
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == in_string:
                in_string = None
            continue
        if char in {"'", '"'}:
            in_string = char
            continue
        if char in pairs:
            stack.append(pairs[char])
            continue
        if char in closers and stack and char == stack[-1]:
            stack.pop()
            continue
        if char == "=" and not stack and index + 1 < len(text) and text[index + 1] == ">":
            return index
    return -1


def parse_php_key(expr):
    raw = expr.strip()
    if raw.startswith("'") or raw.startswith('"'):
        return strip_quotes(raw)
    return raw


def strip_quotes(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def skip_spaces(text, index):
    while index < len(text) and text[index].isspace():
        index += 1
    return index


def build_name(route):
    path = route["path"].strip("/").replace("/", "_").replace("{", "").replace("}", "")
    return f"{route['method'].lower()}_{path or 'root'}"


def default_output_path(project_dir):
    reports = os.path.join(project_dir, "api-tests", "eolink", "reports")
    os.makedirs(reports, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return os.path.join(reports, f"laravel-api-docs-{stamp}.json")


def read_text(path):
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def write_json(path, payload):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def resolve_path(project_dir, path):
    if not path or os.path.isabs(path):
        return path
    return os.path.join(project_dir, path)


def load_optional_config(args, project_dir):
    candidates = []
    if args.config:
        candidates.append(resolve_path(project_dir, args.config))
    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates.extend([
        os.path.join(project_dir, "api-tests", "eolink", "api_test_config.json"),
        os.path.join(project_dir, "api-tests", "api_test_config.json"),
        os.path.join(project_dir, "api_test_config.json"),
        os.path.join(skill_dir, "api_test_config.json"),
    ])
    for path in candidates:
        if path and os.path.exists(path):
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
    return None


def resolve_route_auth_type(route, config):
    path = route.get("path", "")
    route_auth = config.get("route_auth", {})
    if matches_any_pattern(path, route_auth.get("public_patterns")):
        return "public"
    if matches_any_pattern(path, route_auth.get("openapi_patterns")):
        return "openapi"
    if matches_any_pattern(path, route_auth.get("admin_patterns")):
        return "admin"
    if matches_any_pattern(path, route_auth.get("store_patterns")):
        return "store"
    if re.search(r"/openapi(?:/|$)", path):
        return "openapi"
    if re.search(r"/admin(?:/|$)", path):
        return "admin"
    return route_auth.get("default", "public")


def resolve_target_name(route, config, cli_target):
    if cli_target and cli_target != "auto":
        return cli_target
    auth_type = resolve_route_auth_type(route, config)
    if auth_type in {"openapi", "admin"}:
        return auth_type
    return "frontend"


def matches_any_pattern(path, patterns):
    if not patterns:
        return False
    return any(pattern and pattern in path for pattern in patterns)


def build_auth_headers(config, auth_type):
    auth_profiles = config.get("auth_profiles", {})
    profile = auth_profiles.get(auth_type, default_auth_profile(auth_type))
    header_name = profile.get("header") or "Authorization"
    scheme = profile.get("scheme", "")
    token = profile.get("token")
    value = profile.get("value")
    if value:
        return {header_name: value}
    if token:
        prefix = f"{scheme} " if scheme else ""
        return {header_name: f"{prefix}{token}"}
    return {}


def default_auth_profile(auth_type):
    defaults = {
        "openapi": {"header": "Authorization", "scheme": "Bearer", "token": "{{open_api_token}}"},
        "admin": {"header": "Authorization", "scheme": "Bearer", "token": "{{admin_api_token}}"},
        "store": {"header": "Authorization", "scheme": "Bearer", "token": "{{store_api_token}}"},
        "public": {},
    }
    return defaults.get(auth_type, {})


def resolve_target_config(config, target_name):
    target = (config.get("targets") or {}).get(target_name, {})
    base_url = str(target.get("base_url") or config.get("base_url") or "").rstrip("/")
    return target, base_url


def join_url(base_url, path):
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return urllib.parse.urljoin(f"{base_url}/", path.lstrip("/"))


def try_json(text):
    try:
        return json.loads(text) if text else None
    except json.JSONDecodeError:
        return None


def redact_headers(headers):
    return {key: ("***" if key.lower() in {"authorization", "eo-secret-key", "cookie"} else value) for key, value in headers.items()}


def infer_field_label(name):
    mapping = {
        "id": "主键 ID",
        "name": "名称",
        "title": "标题",
        "search": "关键词",
        "status": "状态",
        "state_type": "状态类型",
        "active": "是否有效",
        "enabled": "启用状态",
        "is_code": "是否优惠码",
        "auto_coupon": "是否自动折扣",
        "adjustment_type": "优惠调整类型",
        "filter_type": "适用对象类型",
        "type": "类型",
        "content": "内容",
        "remark": "备注",
        "description": "描述",
        "email": "邮箱",
        "mobile": "手机号",
        "phone": "电话",
        "password": "密码",
        "avatar": "头像",
        "image": "图片",
        "sort": "排序",
        "append": "追加字段",
        "page": "页码",
        "page_size": "每页数量",
        "per_page": "每页数量",
    }
    filter_match = re.fullmatch(r"filter\[([^\]]+)\]", str(name or ""))
    if filter_match:
        name = filter_match.group(1)
    return mapping.get(name, name.replace("_", " "))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)
