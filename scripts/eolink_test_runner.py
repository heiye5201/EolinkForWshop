import argparse
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime


METHODS = {0: "POST", 1: "GET", 2: "PUT", 3: "DELETE", "0": "POST", "1": "GET", "2": "PUT", "3": "DELETE"}


def main():
    parser = argparse.ArgumentParser(description="Eolink API test runner")
    parser.add_argument("action", choices=["init", "search", "group-list", "group-create", "case-group-create", "scene-case-add", "scene-case-edit", "scene-step-add-by-api-doc", "list-cases", "test-gen", "test-run", "api-create", "api-sync", "test-case-add", "test-case-edit"])
    parser.add_argument("--config")
    parser.add_argument("--output")
    parser.add_argument("--project-dir", default=os.getcwd())
    parser.add_argument("--match")
    parser.add_argument("--api-id")
    parser.add_argument("--case-id")
    parser.add_argument("--case-file")
    parser.add_argument("--expected-file")
    parser.add_argument("--doc-file")
    parser.add_argument("--payload-file")
    parser.add_argument("--description")
    parser.add_argument("--route", action="append", default=[])
    parser.add_argument("--routes-file")
    parser.add_argument("--route-list-json")
    parser.add_argument("--path-match", action="append", default=[])
    parser.add_argument("--method")
    parser.add_argument("--name")
    parser.add_argument("--use-artisan", action="store_true")
    parser.add_argument("--fetch-response", action="store_true")
    parser.add_argument("--target", default="auto")
    parser.add_argument("--group-id")
    parser.add_argument("--group-name")
    parser.add_argument("--parent-id")
    parser.add_argument("--automated-project-id")
    parser.add_argument("--priority", type=int, default=0)
    parser.add_argument("--request-mode", choices=["json", "query", "form"], default="json")
    parser.add_argument("--api-project-id")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    project_dir = os.path.abspath(args.project_dir)
    if args.action == "init":
        result = init_config(args, project_dir)
    elif args.action == "test-gen":
        config = load_config(args, project_dir)
        result = generate_cases(args, config, project_dir)
    elif args.action in {"api-create", "api-sync"}:
        config = load_config(args, project_dir)
        result = sync_apis(args, config, project_dir, update_existing=args.action == "api-sync")
    elif args.action in {"test-case-add", "test-case-edit"}:
        config = load_config(args, project_dir)
        result = sync_test_case(args, config, project_dir, editing=args.action == "test-case-edit")
    else:
        config = load_config(args, project_dir)
        if args.action == "search":
            result = search(args, config, project_dir)
        elif args.action == "group-list":
            result = list_groups(args, config, project_dir)
        elif args.action == "group-create":
            result = create_group(args, config, project_dir)
        elif args.action == "case-group-create":
            result = create_case_group(args, config, project_dir)
        elif args.action == "scene-case-add":
            result = create_scene_case(args, config, project_dir)
        elif args.action == "scene-case-edit":
            result = edit_scene_case(args, config, project_dir)
        elif args.action == "scene-step-add-by-api-doc":
            result = add_scene_step_by_api_doc(args, config, project_dir)
        elif args.action == "list-cases":
            result = list_cases(args, config, project_dir)
        else:
            result = test_run(args, config, project_dir)

    output = args.output or result.get("default_output")
    if output:
        write_json(output, result)
    print(json.dumps({"ok": result.get("ok"), "output": output}, ensure_ascii=False, indent=2))


def init_config(args, project_dir):
    output = args.output or default_config_path(project_dir)
    if os.path.exists(output) and not args.force:
        raise FileExistsError(f"Config already exists: {output}. Use --force to overwrite.")
    template = build_default_config()
    write_json(output, template)
    return {
        "ok": True,
        "source": "eolink-init",
        "project_dir": project_dir,
        "config_path": output,
        "default_output": None,
        "message": "项目级 Eolink 配置已生成，后续优先读取该配置；未找到时才回退到 skill 配置。",
    }


def default_config_path(project_dir):
    return os.path.join(project_dir, "api-tests", "eolink", "api_test_config.json")


def build_default_config():
    return {
        "_note": "Fill project-level config first. Project config has higher priority than the skill config.",
        "eolink": {
            "space_url": "https://apis.eolink.com",
            "secret_key": "replace-with-eolink-open-api-key",
            "space_id": "replace-with-space-id",
            "project_id": "replace-with-project-id",
            "automated_project_id": "replace-with-automated-test-project-id-if-needed",
            "api_base_path": "/api",
        },
        "auth_profiles": {
            "openapi": {
                "header": "Authorization",
                "scheme": "Bearer",
                "token": "{{open_api_token}}",
            },
            "admin": {
                "header": "Authorization",
                "scheme": "Bearer",
                "token": "{{admin_api_token}}",
            },
            "store": {
                "header": "Authorization",
                "scheme": "Bearer",
                "token": "{{store_api_token}}",
            },
            "public": {},
        },
        "route_auth": {
            "openapi_patterns": ["/openapi"],
            "admin_patterns": ["/admin"],
            "store_patterns": ["/store", "/login"],
            "public_patterns": ["/login", "/captcha"],
            "default": "public",
        },
        "route_services": {
            "openapi_patterns": ["/openapi"],
            "admin_patterns": ["/admin"],
            "frontend_patterns": ["/api"],
            "default": "frontend",
        },
        "targets": {
            "openapi": {
                "base_url": "https://openapi.example.com",
                "headers": {
                    "Accept": "application/json",
                },
            },
            "admin": {
                "base_url": "https://admin-api.example.com",
                "headers": {
                    "Accept": "application/json",
                },
            },
            "frontend": {
                "base_url": "https://store-api.example.com",
                "headers": {
                    "Accept": "application/json",
                },
            },
        },
    }


def generate_cases(args, config, project_dir):
    paths = ensure_dirs(project_dir)
    document = load_api_document(args, project_dir)
    apis = normalize_api_documents(document)
    if not apis:
        raise ValueError("No API definitions found for test generation.")
    case_files = []
    for api in apis:
        case = build_generated_case(api, config)
        output = os.path.join(paths["cases"], f"{slugify(case['name'])}.json")
        write_json(output, case)
        case_files.append(output)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return {
        "ok": True,
        "source": "eolink-test-gen",
        "project_dir": project_dir,
        "count": len(case_files),
        "case_files": case_files,
        "default_output": os.path.join(paths["reports"], f"eolink-test-gen-{stamp}.json"),
    }


def sync_apis(args, config, project_dir, update_existing):
    document = load_api_document(args, project_dir)
    apis = normalize_api_documents(document)
    if args.name:
        apis = [api for api in apis if api.get("name") == args.name]
    if not apis:
        raise ValueError("No API definitions found for sync.")
    client = EolinkClient(config)
    results = []
    for api in apis:
        existing = client.find_api(api.get("path"), api.get("method"), api.get("name")) if update_existing else None
        payload = build_eolink_api_payload(api, config, args, existing)
        response = client.create_or_update_http_api(payload)
        results.append({
            "name": api.get("name"),
            "path": api.get("path"),
            "method": api.get("method"),
            "existing_api": existing,
            "payload": payload,
            "response": response,
            "ok": 200 <= response.get("status", 0) < 300,
        })
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    prefix = "eolink-api-sync" if update_existing else "eolink-api-create"
    return {
        "ok": bool(results) and all(item["ok"] for item in results),
        "source": prefix,
        "project_dir": project_dir,
        "count": len(results),
        "results": results,
        "default_output": os.path.join(ensure_dirs(project_dir)["reports"], f"{prefix}-{stamp}.json"),
    }


def sync_test_case(args, config, project_dir, editing):
    client = EolinkClient(config)
    payload = load_test_case_payload(args, config, project_dir, editing)
    if editing:
        response = client.edit_test_case(payload)
        prefix = "eolink-test-case-edit"
    else:
        response = client.add_test_case(payload)
        prefix = "eolink-test-case-add"
    return {
        "ok": 200 <= response.get("status", 0) < 300,
        "source": prefix,
        "project_dir": project_dir,
        "payload": payload,
        "response": response,
        "default_output": report_path(project_dir, prefix),
    }


def load_test_case_payload(args, config, project_dir, editing):
    if args.payload_file:
        payload = load_json(resolve_project_path(project_dir, args.payload_file))
    elif args.case_file:
        case_path = resolve_project_path(project_dir, args.case_file)
        if os.path.isdir(case_path):
            raise ValueError("test-case-add/edit with --case-file requires a single json file, not a directory")
        payload = build_platform_test_case_payload(load_json(case_path), config, args, editing)
    else:
        raise ValueError("test-case-add/edit requires --payload-file or --case-file")
    return normalize_test_case_payload(payload, config, args, editing)


def load_api_document(args, project_dir):
    if args.doc_file:
        return load_json(resolve_project_path(project_dir, args.doc_file))
    return generate_document_from_code(args, project_dir)


def generate_document_from_code(args, project_dir):
    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    generator = os.path.join(skill_dir, "scripts", "laravel_api_doc_generator.py")
    with tempfile.NamedTemporaryFile(prefix="eolink-doc-", suffix=".json", delete=False) as tmp:
        tmp_path = tmp.name
    command = [sys.executable, generator, "--project-dir", project_dir, "--output", tmp_path, "--target", args.target]
    if args.fetch_response:
        command.append("--fetch-response")
    if args.method:
        command.extend(["--method", args.method])
    if args.use_artisan:
        command.append("--use-artisan")
    for value in args.route:
        command.extend(["--route", value])
    if args.routes_file:
        command.extend(["--routes-file", args.routes_file])
    if args.route_list_json:
        command.extend(["--route-list-json", args.route_list_json])
    for value in args.path_match:
        command.extend(["--path-match", value])
    if args.config:
        command.extend(["--config", args.config])
    try:
        subprocess.run(command, check=True, cwd=project_dir, capture_output=True, text=True)
        return load_json(tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def normalize_api_documents(document):
    if isinstance(document, dict) and isinstance(document.get("apis"), list):
        return document.get("apis", [])
    if isinstance(document, list):
        return document
    if isinstance(document, dict) and document.get("path") and document.get("method"):
        return [document]
    return []


def build_generated_case(api, config):
    route = {"path": api.get("path") or "/", "method": api.get("method") or "GET"}
    request = api.get("request") or {}
    request_payload = build_request_payload(route, request)
    auth_type = resolve_route_auth_type(route, config)
    target_name = resolve_target_name(route, config, "auto")
    response = api.get("response") or {}
    expected = build_expected_from_response(response)
    return {
        "name": api.get("name") or build_case_name(route),
        "type": "rest",
        "source": "eolink-auto-generated",
        "description": "根据代码或接口定义自动生成",
        "target": target_name,
        "auth_type": auth_type,
        "request": {
            "method": route["method"],
            "path": route["path"],
            "path_params": request_payload["path_params"],
            "headers": {"Accept": "application/json"},
            "query": request_payload["query"],
            "json": request_payload["json"],
        },
        "expected": expected,
        "meta": {
            "controller": api.get("controller"),
            "action": api.get("action"),
            "field_labels": request.get("field_labels", {}),
        },
    }


def build_eolink_api_payload(api, config, args, existing=None):
    route = {"path": api.get("path") or "/", "method": (api.get("method") or "GET").upper()}
    request = api.get("request") or {}
    response = api.get("response") or {}
    eolink = config.get("eolink", {})
    request_params = build_eolink_request_params(route, request)
    request_model = build_eolink_request_model(route, request, request_params)
    success_status = build_eolink_success_status(response)
    success_mock = build_eolink_success_mock(response)
    failure_mock = build_eolink_failure_mock(response)
    payload = {
        "space_id": eolink.get("space_id"),
        "project_id": eolink.get("project_id"),
        "api_name": api.get("name") or build_case_name(route),
        "api_url": route["path"],
        "api_request_type": route["method"].lower(),
        "api_protocol": "http",
        "api_status": api.get("api_status") or api.get("status"),
        "starred": api.get("starred"),
        "api_request_param_type": request_model["param_type"],
        "api_request_param_json_type": request_model["param_json_type"],
        "api_request_raw": request_model["request_raw"],
        "api_request_param": request_model["api_request_param"],
        "api_success_mock": success_mock,
        "api_failure_mock": failure_mock,
        "api_success_status_code": str(success_status),
        "api_result_param": build_eolink_api_result_param(response),
    }
    payload = merge_eolink_payload_overrides(payload, api)
    group_id = args.group_id or eolink.get("default_group_id")
    if group_id:
        payload["group_id"] = group_id
    if existing and existing.get("api_id"):
        payload["api_id"] = existing["api_id"]
    return {key: value for key, value in payload.items() if value not in (None, "", [], {})}


def build_eolink_request_params(route, request):
    fields = request.get("fields") or {}
    path_params = request_path_params_from_api(route.get("path") or "/", request)
    grouped = {"path": [], "query": [], "header": [], "body": []}
    body_index = {}
    for name, definition in fields.items():
        param_from = resolve_param_from(route, request, name, definition, path_params)
        if param_from == "path":
            grouped["path"].append(build_eolink_param_item(name, definition, param_from, (request.get("required") or [])))
        elif param_from == "query":
            grouped["query"].append(build_eolink_param_item(name, definition, param_from, (request.get("required") or [])))
        elif param_from == "header":
            grouped["header"].append(build_eolink_param_item(name, definition, param_from, (request.get("required") or [])))
        else:
            add_body_param_item(grouped["body"], body_index, name, definition, request, param_from)
    headers = request.get("headers") or {}
    for name, value in headers.items():
        grouped["header"].append({
            "param_key": name,
            "param_name": name,
            "param_type": 0,
            "param_value": value,
            "default": value,
            "param_note": "",
            "param_not_null": 0,
            "param_from": "header",
        })
    return {
        "path": finalize_param_items(grouped["path"]),
        "query": finalize_param_items(grouped["query"]),
        "header": finalize_param_items(grouped["header"]),
        "body": finalize_param_items(grouped["body"]),
    }


def request_path_params_from_api(path, request):
    return extract_path_params(path)


def build_eolink_request_raw_example(route, request_payload):
    if route.get("method") in {"GET", "DELETE"}:
        sample = request_payload.get("query") or {}
    else:
        sample = request_payload.get("json") or {}
    return json.dumps(sample, ensure_ascii=False)


def build_eolink_success_status(response):
    return 200 if response.get("status") in {None, "static", "live"} else response.get("http_status", 200)


def build_eolink_success_mock(response):
    body = response.get("body")
    if body is None:
        return None
    if isinstance(body, (dict, list)):
        return json.dumps(body, ensure_ascii=False)
    return str(body)


def build_eolink_failure_mock(response):
    failure = response.get("failure_body")
    if failure is None:
        return None
    if isinstance(failure, (dict, list)):
        return json.dumps(failure, ensure_ascii=False)
    return str(failure)


def render_field_description(definition):
    rules = definition.get("rules") or []
    desc = definition.get("description") or definition.get("label") or ""
    if rules:
        return f"{desc}；规则: {'|'.join(rules)}" if desc else f"规则: {'|'.join(rules)}"
    return desc


def infer_field_label(name):
    mapping = {
        "id": "主键 ID",
        "page": "页码",
        "page_size": "每页数量",
        "per_page": "每页数量",
        "sort": "排序",
        "append": "追加字段",
        "search": "关键词",
        "title": "标题",
        "description": "描述",
        "status": "状态",
        "state_type": "状态类型",
        "active": "是否有效",
        "enabled": "启用状态",
        "is_code": "是否优惠码",
        "auto_coupon": "是否自动折扣",
        "adjustment_type": "优惠调整类型",
        "filter_type": "适用对象类型",
    }
    normalized = str(name or "")
    filter_match = re.fullmatch(r"filter\[([^\]]+)\]", normalized)
    if filter_match:
        normalized = filter_match.group(1)
    return mapping.get(normalized, normalized.replace("_", " "))


def map_param_type(value):
    mapping = {
        "integer": 3,
        "number": 14,
        "boolean": 9,
        "array": 12,
        "object": 13,
        "file": 1,
        "string": 0,
    }
    return mapping.get(value, 0)


def resolve_param_from(route, request, name, definition, path_params):
    explicit = definition.get("param_from") or definition.get("in") or definition.get("location") or definition.get("source")
    if explicit in {"path", "query", "body", "header"}:
        return explicit
    field_sources = request.get("field_sources") or {}
    if field_sources.get(name) in {"path", "query", "body", "header"}:
        return field_sources[name]
    if name in path_params:
        return "path"
    if route.get("method") in {"GET", "DELETE"}:
        return "query"
    if is_likely_query_param(name, definition):
        return "query"
    return "body"


def is_likely_query_param(name, definition):
    if definition.get("type") == "file":
        return False
    candidates = {"page", "limit", "per_page", "page_size", "sort", "order", "keyword", "search", "status"}
    return name in candidates


def resolve_body_type(route, request, body_params):
    explicit = request.get("body_type") or request.get("content_type") or request.get("request_type")
    if explicit:
        text = str(explicit).lower()
        if text in {"json", "raw_json", "application/json"}:
            return "json"
        if text in {"raw", "text/plain"}:
            return "raw"
        if text in {"xml", "application/xml", "text/xml"}:
            return "xml"
        if text in {"binary", "application/octet-stream"}:
            return "binary"
        if text in {"form-data", "multipart/form-data", "multipart"}:
            return "form-data"
        if text in {"x-www-form-urlencoded", "form", "form-urlencoded"}:
            return "form-data"
    if any(item.get("param_type") == 1 for item in flatten_param_items(body_params)):
        return "form-data"
    if request.get("type") == "array":
        return "form-data"
    return "json"


def build_eolink_request_model(route, request, request_params):
    body_params = request_params.get("body", [])
    body_type = resolve_body_type(route, request, body_params)
    api_request_param = list(request_params.get("path", [])) + list(request_params.get("query", [])) + list(request_params.get("header", [])) + list(body_params)
    param_json_type = request.get("type") or "object"
    explicit_param_type = request.get("api_request_param_type") or request.get("param_type")
    if explicit_param_type:
        param_type = str(explicit_param_type)
    else:
        param_type = body_type if body_params else "form-data"
    if param_type == "json":
        sample = build_raw_json_example(body_params, param_json_type)
        request_raw = json.dumps(sample, ensure_ascii=False)
    elif param_type in {"raw", "xml"}:
        request_raw = str(request.get("raw") or "")
    else:
        request_raw = "{}"
    return {
        "param_type": param_type,
        "param_json_type": param_json_type,
        "request_raw": request_raw,
        "api_request_param": api_request_param,
    }


def merge_eolink_payload_overrides(payload, api):
    for key in [
        "api_name",
        "api_url",
        "api_request_type",
        "api_protocol",
        "api_status",
        "starred",
        "api_request_param_type",
        "api_request_param_json_type",
        "api_request_raw",
        "api_request_param",
        "api_desc",
        "api_success_mock",
        "api_failure_mock",
        "api_success_status_code",
        "api_success_content_type",
        "api_result_param",
        "group_id",
        "group_name",
        "api_id",
    ]:
        if key in api and api.get(key) is not None:
            payload[key] = api.get(key)
    return payload


def build_response_param_list(body):
    if isinstance(body, dict):
        return [build_response_param_item(key, value) for key, value in body.items()]
    if isinstance(body, list) and body:
        sample = next((item for item in body if item is not None), None)
        if isinstance(sample, dict):
            return [build_response_param_item(key, value) for key, value in sample.items()]
        if sample is not None:
            return [build_response_param_item("item", sample)]
    return []


def build_response_param_item(name, value):
    item = {
        "param_key": name,
        "param_not_null": 1 if value is not None else 0,
        "param_name": name,
        "param_type": infer_response_param_type(value),
        "param_value": value,
    }
    if isinstance(value, dict):
        item["child_list"] = [build_response_param_item(key, child) for key, child in value.items()]
    elif isinstance(value, list):
        sample = next((child for child in value if child is not None), None)
        if isinstance(sample, dict):
            item["child_list"] = [build_response_param_item(key, child) for key, child in sample.items()]
        elif sample is not None:
            item["child_list"] = [build_response_param_item("item", sample)]
    if isinstance(value, str):
        item["min_length"] = len(value)
        item["max_length"] = max(len(value), 255)
    return item


def infer_response_param_type(value):
    if value is None:
        return 15
    if isinstance(value, bool):
        return 9
    if isinstance(value, int):
        return 3
    if isinstance(value, float):
        return 14
    if isinstance(value, list):
        return 12
    if isinstance(value, dict):
        return 13
    return 0


def build_raw_json_example(body_params, param_json_type="object"):
    output = {}
    for item in body_params:
        output[item["param_key"]] = build_param_example(item)
    if param_json_type == "array":
        return [output]
    return output


def build_eolink_api_result_param(response):
    body = response.get("body")
    http_status = build_eolink_success_status(response)
    response_type = infer_response_body_type(body)
    item = {
        "response_code": http_status,
        "response_name": "成功",
        "response_type": response_type,
        "is_default": True,
    }
    if response_type == "json":
        item["param_json_type"] = "array" if isinstance(body, list) else "object"
        item["param_list"] = build_response_param_list(body)
    elif response_type == "raw":
        item["raw"] = "" if body is None else str(body)
    elif response_type == "binary":
        item["binary"] = "" if body is None else str(body)
    return [item]


def infer_response_body_type(body):
    if isinstance(body, (dict, list)):
        return "json"
    return "raw"


def build_eolink_param_item(name, definition, param_from, required_fields, force_type=None):
    param_key = name.split(".")[-1]
    example = definition.get("example")
    note = render_field_description(definition)
    item = {
        "param_key": param_key,
        "param_name": definition.get("label") or infer_field_label(param_key),
        "param_type": force_type if force_type is not None else map_param_type(definition.get("type")),
        "param_value": example,
        "default": example,
        "param_note": note,
        "param_not_null": 1 if name in required_fields else 0,
        "param_from": param_from,
        "child_list": [],
    }
    if isinstance(example, str):
        item["min_length"] = len(example)
        item["max_length"] = max(len(example), 255)
    return item


def add_body_param_item(container, index, name, definition, request, param_from):
    required_fields = request.get("required") or []
    segments = split_param_segments(name)
    current_container = container
    current_index = index
    current_name = []
    for idx, segment in enumerate(segments):
        current_name.append(segment["key"])
        is_last = idx == len(segments) - 1
        key = segment["key"]
        if key not in current_index:
            explicit_name = ".".join(current_name)
            if is_last:
                node_definition = definition
                force_type = None
            else:
                node_definition = (request.get("fields") or {}).get(explicit_name, {"label": infer_field_label(key), "type": "array" if segment["array"] else "object", "example": [] if segment["array"] else {}})
                force_type = 12 if segment["array"] else 13
            node = build_eolink_param_item(explicit_name, node_definition, param_from, required_fields, force_type=force_type)
            node["_child_map"] = {}
            current_container.append(node)
            current_index[key] = node
        node = current_index[key]
        if is_last:
            override = build_eolink_param_item(name, definition, param_from, required_fields)
            child_map = node.get("_child_map", {})
            node.clear()
            node.update(override)
            node["_child_map"] = child_map
            node["child_list"] = node.get("child_list", [])
        current_container = node.setdefault("child_list", [])
        current_index = node.setdefault("_child_map", {})


def split_param_segments(name):
    raw_segments = str(name).split(".")
    output = []
    idx = 0
    while idx < len(raw_segments):
        segment = raw_segments[idx]
        if segment == "*":
            idx += 1
            continue
        is_array = idx + 1 < len(raw_segments) and raw_segments[idx + 1] == "*"
        output.append({"key": segment, "array": is_array})
        idx += 2 if is_array else 1
    return output or [{"key": str(name), "array": False}]


def finalize_param_items(items):
    for item in items:
        child_map = item.pop("_child_map", None)
        if item.get("child_list"):
            finalize_param_items(item["child_list"])
        elif "child_list" in item and not item["child_list"]:
            item.pop("child_list", None)
        if child_map is not None and not item.get("child_list"):
            item.pop("child_list", None)
    return items


def flatten_param_items(items):
    output = []
    for item in items:
        output.append(item)
        output.extend(flatten_param_items(item.get("child_list") or []))
    return output


def build_param_example(item):
    if item.get("param_type") == 13:
        output = {}
        for child in item.get("child_list") or []:
            output[child["param_key"]] = build_param_example(child)
        return output
    if item.get("param_type") == 12:
        children = item.get("child_list") or []
        if not children:
            return []
        if len(children) == 1 and children[0].get("param_key") == "item":
            return [build_param_example(children[0])]
        output = {}
        for child in children:
            output[child["param_key"]] = build_param_example(child)
        return [output]
    return item.get("param_value")


def build_platform_test_case_payload(case, config, args, editing):
    eolink = config.get("eolink", {})
    request = case.get("request") or {}
    method = (request.get("method") or "GET").upper()
    path = request.get("path") or "/"
    body = request.get("json") or {}
    query = request.get("query") or {}
    headers = request.get("headers") or {}
    path_params = request.get("path_params") or {}
    body_type = infer_case_request_type(body, headers)
    payload = {
        "space_id": eolink.get("space_id"),
        "project_id": eolink.get("project_id"),
        "case_name": case.get("name") or args.name,
        "priority": case.get("priority") or "P0",
        "tags": case.get("tags") or [],
        "case_data": {
            "url": path,
            "request_type": request_type_to_code(body_type),
            "api_request_type": method_to_case_request_code(method),
            "api_request_param_json_type": 1 if isinstance(body, list) else 0,
            "message_encoding": "utf-8",
            "headers": build_case_header_items(headers),
            "params": build_case_param_items(body),
            "url_param": build_case_simple_param_items(query),
            "restful_param": build_case_simple_param_items(path_params),
            "script": {"before": "", "after": ""},
        },
        "advanced_setting": {
            "request_redirect": 1,
            "check_ssl": 0,
        },
        "status_code_verification": build_case_status_code_verification(case.get("expected") or {}),
        "response_result_verification": {},
        "response_time_verification": {},
        "response_header_verification": {},
    }
    if body_type == "raw":
        payload["case_data"]["raw"] = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
    if not editing:
        payload["api_id"] = args.api_id
    return payload


def normalize_test_case_payload(payload, config, args, editing):
    data = dict(payload)
    eolink = config.get("eolink", {})
    data.setdefault("space_id", eolink.get("space_id"))
    data.setdefault("project_id", eolink.get("project_id"))
    if editing:
        data["case_id"] = data.get("case_id") or args.case_id
        if not data.get("case_id"):
            raise ValueError("test-case-edit requires case_id in --payload-file or --case-id")
    else:
        data["api_id"] = data.get("api_id") or args.api_id
        if not data.get("api_id"):
            raise ValueError("test-case-add requires api_id in --payload-file or --api-id")
    if not data.get("space_id") or not data.get("project_id"):
        raise ValueError("Missing eolink.space_id or eolink.project_id")
    if not data.get("case_name"):
        data["case_name"] = args.name
    if not data.get("case_name"):
        raise ValueError("Missing case_name")
    return data


def infer_case_request_type(body, headers):
    content_type = ""
    for key, value in headers.items():
        if str(key).lower() == "content-type":
            content_type = str(value).lower()
            break
    if "application/xml" in content_type or "text/xml" in content_type:
        return "xml"
    if "multipart/form-data" in content_type:
        return "form-data"
    if "text/plain" in content_type:
        return "raw"
    if isinstance(body, str):
        return "raw"
    return "json"


def request_type_to_code(value):
    mapping = {"form-data": 0, "raw": 1, "json": 2, "xml": 3}
    return mapping.get(str(value).lower(), 2)


def method_to_case_request_code(method):
    reverse = {"POST": 0, "GET": 1, "PUT": 2, "DELETE": 3, "HEAD": 4, "OPTIONS": 5, "PATCH": 6}
    return reverse.get((method or "GET").upper(), 1)


def build_case_header_items(headers):
    items = []
    for key, value in headers.items():
        items.append({
            "header_name": key,
            "header_value": value,
            "checkbox": "1",
        })
    return items


def build_case_param_items(body):
    if body is None:
        return []
    if isinstance(body, list):
        return [{"param_type": "12", "param_key": "item", "checkbox": "1", "param_info": "", "child_list": build_case_param_items(body[0] if body else {})}]
    if isinstance(body, dict):
        return [build_case_param_item(key, value) for key, value in body.items()]
    return []


def build_case_param_item(key, value):
    item = {
        "param_type": str(infer_case_param_type(value)),
        "param_key": key,
        "checkbox": "1",
        "param_info": value if value is not None and not isinstance(value, (dict, list)) else "",
        "child_list": [],
    }
    if isinstance(value, dict):
        item["child_list"] = [build_case_param_item(child_key, child_value) for child_key, child_value in value.items()]
    elif isinstance(value, list):
        if value:
            sample = value[0]
            if isinstance(sample, dict):
                item["child_list"] = [build_case_param_item(child_key, child_value) for child_key, child_value in sample.items()]
            elif sample is not None:
                item["child_list"] = [build_case_param_item("item", sample)]
    return item


def infer_case_param_type(value):
    if value is None:
        return 15
    if isinstance(value, bool):
        return 8
    if isinstance(value, list):
        return 12
    if isinstance(value, dict):
        return 13
    if isinstance(value, (int, float)):
        return 14
    return 0


def build_case_simple_param_items(values):
    items = []
    for key, value in (values or {}).items():
        items.append({
            "param_key": key,
            "param_info": value,
            "checkbox": "1",
        })
    return items


def build_case_status_code_verification(expected):
    http_status = expected.get("http_status")
    if http_status is None:
        return {}
    return {"check_status": True, "status_code": str(http_status)}


def method_to_code(method):
    reverse = {"POST": 0, "GET": 1, "PUT": 2, "DELETE": 3, "PATCH": 2}
    return reverse.get((method or "GET").upper(), 1)


def build_request_payload(route, request):
    fields = request.get("fields", {})
    body = {}
    query = {}
    path_values = {}
    path_params = extract_path_params(route.get("path"))
    for name, definition in fields.items():
        example = definition.get("example")
        if name in path_params:
            path_values[name] = example if example is not None else default_path_param_value(name)
            continue
        if route.get("method") in {"GET", "DELETE"}:
            query[name] = example
        else:
            body[name] = example
    for name in path_params:
        path_values.setdefault(name, default_path_param_value(name))
    return {"json": body, "query": query, "path_params": path_values}


def extract_path_params(path):
    output = set()
    for part in urllib.parse.unquote(path or "").split("/"):
        if part.startswith("{") and part.endswith("}"):
            output.add(part[1:-1])
    return output


def build_expected_from_response(response):
    body = response.get("body")
    expected = {"http_status": 200}
    if isinstance(body, dict):
        for key, value in body.items():
            if isinstance(value, (str, int, float, bool)) or value is None:
                expected[f"body.{key}"] = value
    return expected


def build_case_name(route):
    return f"{str(route.get('method', 'GET')).lower()}_{slugify(route.get('path', 'root'))}"


def default_path_param_value(name):
    return 1 if name == "id" or name.endswith("_id") else f"sample_{name}"


def search(args, config, project_dir):
    if not args.match:
        raise ValueError("search requires --match")
    client = EolinkClient(config)
    response = client.search_apis(args.match)
    return {
        "ok": 200 <= response["status"] < 300,
        "source": "eolink-search",
        "project_dir": project_dir,
        "request": {"match": args.match},
        "response": response,
        "default_output": report_path(project_dir, "eolink-search"),
    }


def list_groups(args, config, project_dir):
    client = EolinkClient(config)
    response = client.get_group_list()
    return {
        "ok": 200 <= response["status"] < 300,
        "source": "eolink-group-list",
        "project_dir": project_dir,
        "response": response,
        "default_output": report_path(project_dir, "eolink-group-list"),
    }


def create_group(args, config, project_dir):
    if not args.group_name and not args.name:
        raise ValueError("group-create requires --group-name or --name")
    client = EolinkClient(config)
    group_name = args.group_name or args.name
    response = client.add_group(group_name)
    return {
        "ok": 200 <= response["status"] < 300,
        "source": "eolink-group-create",
        "project_dir": project_dir,
        "request": {"group_name": group_name},
        "response": response,
        "default_output": report_path(project_dir, "eolink-group-create"),
    }


def create_case_group(args, config, project_dir):
    if not args.group_name and not args.name:
        raise ValueError("case-group-create requires --group-name or --name")
    client = EolinkClient(config)
    group_name = args.group_name or args.name
    response = client.add_case_group(group_name, args.parent_id or args.group_id, args.automated_project_id)
    return {
        "ok": response_success(response),
        "source": "eolink-case-group-create",
        "project_dir": project_dir,
        "request": {
            "group_name": group_name,
            "parent_id": args.parent_id or args.group_id,
            "automated_project_id": response.get("project_id"),
        },
        "response": response,
        "default_output": report_path(project_dir, "eolink-case-group-create"),
    }


def create_scene_case(args, config, project_dir):
    if not args.group_id and not args.payload_file:
        raise ValueError("scene-case-add requires --group-id or --payload-file")
    if not args.name and not args.payload_file:
        raise ValueError("scene-case-add requires --name or --payload-file")
    client = EolinkClient(config)
    automated_project_id = client.resolve_automated_project_id(args.automated_project_id)
    payload = load_scene_case_payload(args, client, automated_project_id, project_dir)
    response = client.add_scene_case(payload, args.request_mode)
    case_data = payload.get("data") or {}
    return {
        "ok": response_success(response),
        "source": "eolink-scene-case-add",
        "project_dir": project_dir,
        "request": {
            "case_name": case_data.get("case_name"),
            "group_id": case_data.get("group_id"),
            "priority": case_data.get("priority"),
            "automated_project_id": automated_project_id,
            "request_mode": args.request_mode,
        },
        "payload": payload,
        "response": response,
        "default_output": report_path(project_dir, "eolink-scene-case-add"),
    }


def load_scene_case_payload(args, client, automated_project_id, project_dir):
    if args.payload_file:
        payload = load_json(resolve_project_path(project_dir, args.payload_file))
    else:
        payload = {
            "space_id": client.space_id,
            "project_id": automated_project_id,
            "data": {
                "group_id": int(args.group_id),
                "case_name": args.name,
                "priority": args.priority,
            },
        }
        if args.description:
            payload["data"]["case_desc"] = args.description
    payload.setdefault("space_id", client.space_id)
    payload.setdefault("project_id", automated_project_id)
    if "data" not in payload:
        data = {
            "group_id": payload.pop("group_id", None),
            "case_name": payload.pop("case_name", None) or payload.pop("test_case_name", None) or payload.pop("name", None),
            "priority": payload.pop("priority", args.priority),
        }
        case_desc = payload.pop("case_desc", None) or payload.pop("description", None)
        if case_desc:
            data["case_desc"] = case_desc
        payload["data"] = {key: value for key, value in data.items() if value is not None}
    return payload


def edit_scene_case(args, config, project_dir):
    if not args.case_id and not args.payload_file:
        raise ValueError("scene-case-edit requires --case-id or --payload-file")
    if not args.group_id and not args.payload_file:
        raise ValueError("scene-case-edit requires --group-id or --payload-file")
    if not args.name and not args.payload_file:
        raise ValueError("scene-case-edit requires --name or --payload-file")
    client = EolinkClient(config)
    automated_project_id = client.resolve_automated_project_id(args.automated_project_id)
    payload = load_scene_case_edit_payload(args, client, automated_project_id, project_dir)
    response = client.edit_scene_case(payload, args.request_mode)
    case_data = payload.get("data") or {}
    return {
        "ok": response_success(response),
        "source": "eolink-scene-case-edit",
        "project_dir": project_dir,
        "request": {
            "case_id": case_data.get("case_id"),
            "case_name": case_data.get("case_name"),
            "group_id": case_data.get("group_id"),
            "priority": case_data.get("priority"),
            "automated_project_id": automated_project_id,
            "request_mode": args.request_mode,
        },
        "payload": payload,
        "response": response,
        "default_output": report_path(project_dir, "eolink-scene-case-edit"),
    }


def load_scene_case_edit_payload(args, client, automated_project_id, project_dir):
    payload = load_scene_case_payload(args, client, automated_project_id, project_dir)
    data = payload.setdefault("data", {})
    data.setdefault("case_id", int(args.case_id) if args.case_id else None)
    payload["data"] = {key: value for key, value in data.items() if value is not None}
    return payload


def add_scene_step_by_api_doc(args, config, project_dir):
    if not args.case_id and not args.payload_file:
        raise ValueError("scene-step-add-by-api-doc requires --case-id or --payload-file")
    if not args.api_id and not args.payload_file:
        raise ValueError("scene-step-add-by-api-doc requires --api-id or --payload-file")
    client = EolinkClient(config)
    automated_project_id = client.resolve_automated_project_id(args.automated_project_id)
    payload = load_scene_step_by_api_doc_payload(args, client, automated_project_id, project_dir)
    response = client.add_scene_step_by_api_doc(payload, args.request_mode)
    return {
        "ok": response_success(response),
        "source": "eolink-scene-step-add-by-api-doc",
        "project_dir": project_dir,
        "request": {
            "case_id": payload.get("case_id"),
            "api_id": payload.get("api_id"),
            "api_project_id": payload.get("api_project_id"),
            "automated_project_id": automated_project_id,
            "request_mode": args.request_mode,
        },
        "payload": payload,
        "response": response,
        "default_output": report_path(project_dir, "eolink-scene-step-add-by-api-doc"),
    }


def load_scene_step_by_api_doc_payload(args, client, automated_project_id, project_dir):
    if args.payload_file:
        payload = load_json(resolve_project_path(project_dir, args.payload_file))
    else:
        eolink = client.config_eolink
        payload = {
            "space_id": client.space_id,
            "project_id": automated_project_id,
            "case_id": int(args.case_id),
            "api_id": [int(args.api_id)],
            "api_project_id": args.api_project_id or eolink.get("project_id"),
        }
        if args.name:
            payload["name"] = args.name
            payload["step_name"] = args.name
    payload.setdefault("space_id", client.space_id)
    payload.setdefault("project_id", automated_project_id)
    if "data" in payload:
        data = payload.pop("data") or {}
        payload.setdefault("case_id", data.get("case_id"))
        payload.setdefault("api_id", data.get("api_id"))
        payload.setdefault("api_project_id", data.get("api_project_id") or data.get("api_doc_project_id"))
        if data.get("name") or data.get("step_name"):
            payload.setdefault("name", data.get("name") or data.get("step_name"))
            payload.setdefault("step_name", data.get("step_name") or data.get("name"))
    if payload.get("api_id") is not None and not isinstance(payload.get("api_id"), list):
        payload["api_id"] = [int(payload["api_id"])]
    payload.setdefault("api_project_id", args.api_project_id or client.config_eolink.get("project_id"))
    return payload


def list_cases(args, config, project_dir):
    if not args.api_id:
        raise ValueError("list-cases requires --api-id")
    client = EolinkClient(config)
    response = client.list_test_cases(args.api_id)
    return {
        "ok": 200 <= response["status"] < 300,
        "source": "eolink-list-cases",
        "project_dir": project_dir,
        "request": {"api_id": args.api_id},
        "response": response,
        "default_output": report_path(project_dir, "eolink-cases"),
    }


def test_run(args, config, project_dir):
    if args.case_file:
        return run_local_cases(args, config, project_dir)
    if not args.api_id and not args.case_id:
        raise ValueError("test-run requires --api-id or --case-id or --case-file")
    client = EolinkClient(config)
    expected = load_optional_json(resolve_project_path(project_dir, args.expected_file)) or {}
    if args.case_id:
        case_detail = client.get_test_case(args.case_id)
        result = execute_rest_case(config, case_detail, expected)
        result["request_source"] = {"case_id": args.case_id}
    else:
        cases = client.list_test_cases(args.api_id)
        case_ids = extract_case_ids(cases)
        results = []
        for case_id in case_ids:
            case_detail = client.get_test_case(case_id)
            item = execute_rest_case(config, case_detail, expected)
            item["request_source"] = {"case_id": case_id}
            results.append(item)
        result = {
            "ok": bool(results) and all(item["ok"] for item in results),
            "source": "eolink-api",
            "request": {"api_id": args.api_id, "case_ids": case_ids},
            "results": results,
        }
    result["project_dir"] = project_dir
    result["default_output"] = report_path(project_dir, "eolink-run")
    return result


def run_local_cases(args, config, project_dir):
    case_files = resolve_local_case_files(args, project_dir)
    if not case_files:
        raise FileNotFoundError("No local eolink case files found.")
    results = []
    for case_file in case_files:
        case = load_json(case_file)
        item = execute_local_case(config, case)
        item["case_file"] = case_file
        item["case_name"] = case.get("name")
        results.append(item)
    return {
        "ok": bool(results) and all(item["ok"] for item in results),
        "source": "eolink-local-case-run",
        "project_dir": project_dir,
        "case_files": case_files,
        "results": results,
        "default_output": report_path(project_dir, "eolink-run"),
    }


def resolve_local_case_files(args, project_dir):
    case_path = resolve_project_path(project_dir, args.case_file)
    if os.path.isdir(case_path):
        return sorted(glob.glob(os.path.join(case_path, "*.json")))
    return [case_path]


def execute_local_case(config, case):
    request = case.get("request", {})
    target_name = case.get("target") or "frontend"
    target, base_url = resolve_target_config(config, target_name)
    if not base_url:
        raise ValueError(f"Missing targets.{target_name}.base_url or base_url")
    headers = {"Accept": "application/json"}
    headers.update(target.get("headers", {}))
    headers.update(build_auth_headers(config, case.get("auth_type") or "public"))
    headers.update(request.get("headers", {}))
    path = interpolate_path_params(request.get("path") or "/", request.get("path_params") or {})
    url = join_url(base_url, path)
    query = request.get("query") or {}
    if query:
        url = f"{url}?{urllib.parse.urlencode(query, doseq=True)}"
    response = send_json(request.get("method") or "GET", url, headers, request.get("json"))
    expected = case.get("expected") or {}
    assertions = assert_local_case(response, expected)
    ok = 200 <= response["status"] < 300 and all(item["ok"] for item in assertions)
    return {
        "ok": ok,
        "source": "eolink-local-case",
        "request": {
            "method": request.get("method"),
            "url": url,
            "headers": redact_headers(headers),
            "path_params": request.get("path_params") or {},
            "json": request.get("json"),
        },
        "response": response,
        "assertions": assertions,
    }


def interpolate_path_params(path, path_params):
    output = path
    for key, value in path_params.items():
        output = output.replace("{" + key + "}", urllib.parse.quote(str(value), safe=""))
    return output


class EolinkClient:
    def __init__(self, config):
        eolink = config.get("eolink", {})
        self.config_eolink = eolink
        self.space_url = eolink.get("space_url", "").rstrip("/")
        self.secret_key = eolink.get("secret_key") or eolink.get("Eo-Secret-Key")
        self.space_id = eolink.get("space_id")
        self.project_id = eolink.get("project_id")
        self.automated_project_id = eolink.get("automated_project_id") or eolink.get("test_project_id")
        self.api_base_path = eolink.get("api_base_path", "/api").strip("/")
        if not self.space_url or not self.secret_key:
            raise ValueError("Missing eolink.space_url or eolink.secret_key")

    def _url(self, path):
        prefix = f"/{self.api_base_path}" if self.api_base_path else ""
        return f"{self.space_url}{prefix}{path}"

    def _request(self, method, path, payload=None, query=None):
        url = self._url(path)
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        headers = {"Eo-Secret-Key": self.secret_key, "Accept": "application/json"}
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                text = resp.read().decode("utf-8", errors="replace")
                return {"status": resp.status, "headers": dict(resp.headers.items()), "json": try_json(text), "text": text}
        except urllib.error.HTTPError as exc:
            text = exc.read().decode("utf-8", errors="replace")
            return {"status": exc.code, "headers": dict(exc.headers.items()), "json": try_json(text), "text": text}

    def _request_form(self, method, path, payload=None, query=None):
        url = self._url(path)
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        headers = {"Eo-Secret-Key": self.secret_key, "Accept": "application/json"}
        data = None
        if payload is not None:
            data = urllib.parse.urlencode(payload).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                text = resp.read().decode("utf-8", errors="replace")
                return {"status": resp.status, "headers": dict(resp.headers.items()), "json": try_json(text), "text": text}
        except urllib.error.HTTPError as exc:
            text = exc.read().decode("utf-8", errors="replace")
            return {"status": exc.code, "headers": dict(exc.headers.items()), "json": try_json(text), "text": text}

    def search_apis(self, keyword):
        payload = {"space_id": self.space_id, "project_id": self.project_id, "keyword": keyword}
        last = None
        for path in ["/v2/api_studio/management/api/search", "/v2/api_beacon/api/basices"]:
            last = self._request("POST", path, payload=payload)
            if last["status"] < 400:
                last["path"] = path
                return last
        return last

    def get_group_list(self):
        payload = {"space_id": self.space_id, "project_id": self.project_id}
        return self._request("POST", "/v2/api_studio/management/api/get_group_list", payload=payload)

    def add_group(self, group_name):
        payload = {"space_id": self.space_id, "project_id": self.project_id, "group_name": group_name, "name": group_name}
        return self._request("POST", "/v2/api_studio/management/api/add_group", payload=payload)

    def search_automated_projects(self):
        payload = {"space_id": self.space_id}
        return self._request("POST", "/v2/api_studio/automated_test/project/search", payload=payload)

    def resolve_automated_project_id(self, project_id=None):
        if project_id:
            return project_id
        if self.automated_project_id:
            return self.automated_project_id
        response = self.search_automated_projects()
        projects = extract_response_items(response.get("json"), "result")
        if len(projects) == 1:
            return projects[0].get("project_id")
        if not projects:
            raise ValueError("No Eolink automated test project found. Create one first or pass --automated-project-id.")
        names = ", ".join(str(item.get("project_name") or item.get("project_id")) for item in projects)
        raise ValueError(f"Multiple Eolink automated test projects found ({names}). Pass --automated-project-id.")

    def add_case_group(self, group_name, parent_id=None, project_id=None):
        automated_project_id = self.resolve_automated_project_id(project_id)
        query = {"space_id": self.space_id, "project_id": automated_project_id, "group_name": group_name}
        if parent_id:
            query["parent_id"] = parent_id
            query["parent_group_id"] = parent_id
        response = self._request("POST", "/v2/api_studio/automated_test/test_case/add_group", query=query)
        response["project_id"] = automated_project_id
        return response

    def add_scene_case(self, payload, request_mode="json"):
        path = "/v2/api_studio/automated_test/test_case/add"
        if request_mode == "query":
            return self._request("POST", path, query=payload)
        if request_mode == "form":
            return self._request_form("POST", path, payload=payload)
        return self._request("POST", path, payload=payload)

    def edit_scene_case(self, payload, request_mode="json"):
        path = "/v2/api_studio/automated_test/test_case/edit"
        if request_mode == "query":
            return self._request("PUT", path, query=payload)
        if request_mode == "form":
            return self._request_form("PUT", path, payload=payload)
        return self._request("PUT", path, payload=payload)

    def add_scene_step_by_api_doc(self, payload, request_mode="json"):
        path = "/v2/api_studio/automated_test/single_case/add_by_api_doc"
        if request_mode == "query":
            return self._request("POST", path, query=payload)
        if request_mode == "form":
            return self._request_form("POST", path, payload=payload)
        return self._request("POST", path, payload=payload)

    def api_info(self, api_id):
        payload = {"space_id": self.space_id, "project_id": self.project_id, "api_id": api_id}
        return self._request("POST", "/v2/api_studio/management/api/api_info", payload=payload)

    def create_or_update_http_api(self, payload):
        return self._request("POST", "/v2/api_studio/management/api/create_or_update_http_api", payload=payload)

    def find_api(self, path, method, name):
        response = self.search_apis(path or name or "")
        items = extract_search_items(response.get("json"))
        target_method = (method or "").upper()
        for item in items:
            item_path = str(item.get("api_uri") or item.get("api_path") or item.get("uri") or item.get("path") or "")
            item_method = METHODS.get(item.get("api_request_type"), str(item.get("api_request_type") or "").upper())
            item_name = str(item.get("api_name") or item.get("name") or "")
            if item_path == (path or "") and (not target_method or item_method == target_method):
                return {"api_id": item.get("api_id") or item.get("id"), "name": item_name, "path": item_path, "method": item_method}
            if name and item_name == name:
                return {"api_id": item.get("api_id") or item.get("id"), "name": item_name, "path": item_path, "method": item_method}
        return None

    def list_test_cases(self, api_id):
        query = {"space_id": self.space_id, "project_id": self.project_id, "api_id": api_id}
        return self._request("GET", "/v2/api_studio/management/test_case/get_list", query=query)

    def get_test_case(self, case_id):
        query = {"space_id": self.space_id, "project_id": self.project_id, "case_id": case_id}
        return self._request("GET", "/v2/api_studio/management/test_case/get_info", query=query)

    def add_test_case(self, payload):
        return self._request("POST", "/v2/api_studio/management/test_case/add", payload=payload)

    def edit_test_case(self, payload):
        return self._request("POST", "/v2/api_studio/management/test_case/edit", payload=payload)


def execute_rest_case(config, case_detail, expected):
    target_name = resolve_target_name({"path": extract_first(unwrap_data(case_detail), ["api_uri", "api_url", "uri", "path", "request_path"]) or "/", "method": extract_method(unwrap_data(case_detail))}, config, "auto")
    target, base_url = resolve_target_config(config, target_name)
    if not base_url:
        raise ValueError(f"Missing targets.{target_name}.base_url or base_url")
    data = unwrap_data(case_detail)
    method = extract_method(data)
    path = extract_first(data, ["api_uri", "api_url", "uri", "path", "request_path"]) or "/"
    url = join_url(base_url, path)
    headers = {"Accept": "application/json"}
    headers.update(target.get("headers", {}))
    headers.update(build_auth_headers(config, resolve_route_auth_type({"path": path, "method": method}, config)))
    headers.update(extract_headers(data))
    body = extract_body(data)
    response = send_json(method, url, headers, body)
    assertions = assert_expected(response.get("json"), expected)
    ok = 200 <= response["status"] < 300 and all(item["ok"] for item in assertions)
    return {
        "ok": ok,
        "source": "eolink",
        "request": {"method": method, "url": url, "headers": redact_headers(headers), "json": body, "target": target_name},
        "response": response,
        "assertions": assertions,
    }


def send_json(method, url, headers, payload=None):
    data = None
    if payload is not None and method != "GET":
        data = json.dumps(payload).encode("utf-8")
        headers = dict(headers)
        headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            text = resp.read().decode("utf-8", errors="replace")
            return {"status": resp.status, "headers": dict(resp.headers.items()), "json": try_json(text), "text": text}
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", errors="replace")
        return {"status": exc.code, "headers": dict(exc.headers.items()), "json": try_json(text), "text": text}
    except urllib.error.URLError as exc:
        return {"status": 0, "headers": {}, "json": None, "text": str(exc.reason)}


def extract_case_ids(cases_response):
    output = []
    collect_case_ids(cases_response.get("json"), output)
    return output


def collect_case_ids(value, output):
    if isinstance(value, dict):
        for key in ("case_id", "test_case_id"):
            if key in value and value[key] not in output:
                output.append(value[key])
                break
        if "id" in value and looks_like_case(value) and value["id"] not in output:
            output.append(value["id"])
        for child in value.values():
            collect_case_ids(child, output)
    elif isinstance(value, list):
        for item in value:
            collect_case_ids(item, output)


def looks_like_case(value):
    return any(marker in value for marker in {"case_name", "test_case_name", "case_title", "api_request_type", "api_uri"})


def extract_search_items(value):
    items = []
    collect_search_items(value, items)
    dedup = []
    seen = set()
    for item in items:
        key = item.get("api_id") or item.get("id") or (item.get("api_uri"), item.get("api_name"))
        if key in seen:
            continue
        seen.add(key)
        dedup.append(item)
    return dedup


def collect_search_items(value, items):
    if isinstance(value, dict):
        if looks_like_api_item(value):
            items.append(value)
        for child in value.values():
            collect_search_items(child, items)
    elif isinstance(value, list):
        for item in value:
            collect_search_items(item, items)


def looks_like_api_item(value):
    if not isinstance(value, dict):
        return False
    return any(marker in value for marker in {"api_uri", "api_name", "api_request_type", "path", "uri"})


def extract_response_items(value, key):
    if not isinstance(value, dict):
        return []
    items = value.get(key)
    return items if isinstance(items, list) else []


def response_success(response):
    status = response.get("status", 0)
    if not (200 <= status < 300):
        return False
    body = response.get("json")
    if isinstance(body, dict) and body.get("status"):
        return body.get("status") == "success"
    return True


def load_config(args, project_dir):
    candidates = []
    if args.config:
        candidates.append(resolve_project_path(project_dir, args.config))
    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates.extend([
        default_config_path(project_dir),
        os.path.join(project_dir, "api-tests", "api_test_config.json"),
        os.path.join(project_dir, "api_test_config.json"),
        os.path.join(skill_dir, "api_test_config.json"),
    ])
    for path in candidates:
        if path and os.path.exists(path):
            return normalize_eolink_config(load_json(path))
    raise FileNotFoundError("Config file not found. Create api-tests/eolink/api_test_config.json in the project or api_test_config.json in the skill directory.")


def normalize_eolink_config(config):
    if not isinstance(config, dict):
        return config
    if isinstance(config.get("eolink"), dict):
        return config
    legacy_keys = {"space_url", "space_id", "project_id", "automated_project_id", "test_project_id", "api_base_path", "secret_key", "Eo-Secret-Key", "api_key", "base_url"}
    if not any(key in config for key in legacy_keys):
        return config
    normalized = dict(config)
    secret_key = config.get("secret_key") or config.get("Eo-Secret-Key") or config.get("api_key")
    api_base_path = config.get("api_base_path") or "/api"
    normalized["eolink"] = {
        "space_url": config.get("space_url"),
        "secret_key": secret_key,
        "space_id": config.get("space_id"),
        "project_id": config.get("project_id"),
        "automated_project_id": config.get("automated_project_id") or config.get("test_project_id"),
        "api_base_path": api_base_path,
    }
    targets = normalized.get("targets") or {}
    base_url = config.get("base_url")
    if base_url and not targets:
        targets = {
            "openapi": {"base_url": base_url, "headers": {"Accept": "application/json"}},
            "admin": {"base_url": base_url, "headers": {"Accept": "application/json"}},
            "frontend": {"base_url": base_url, "headers": {"Accept": "application/json"}},
        }
        normalized["targets"] = targets
    return normalized


def assert_expected(actual, expected):
    assertions = []
    for path, expected_value in expected.items():
        exists, actual_value = get_path(actual, path)
        ok = exists and actual_value == expected_value
        assertions.append({"ok": ok, "path": path, "expected": expected_value, "actual": actual_value if exists else None})
    return assertions


def assert_local_case(response, expected):
    assertions = []
    if "http_status" in expected:
        ok = response.get("status") == expected["http_status"]
        assertions.append({"ok": ok, "path": "http_status", "expected": expected["http_status"], "actual": response.get("status")})
    body = response.get("json")
    for path, expected_value in expected.items():
        if path == "http_status":
            continue
        normalized = path[5:] if path.startswith("body.") else path
        exists, actual_value = get_path(body, normalized)
        ok = exists and actual_value == expected_value
        assertions.append({"ok": ok, "path": path, "expected": expected_value, "actual": actual_value if exists else None})
    return assertions


def get_path(value, path):
    current = value
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            return False, None
    return True, current


def unwrap_data(payload):
    current = payload.get("json", payload) if isinstance(payload, dict) else {}
    return current.get("data") or current.get("result") or current if isinstance(current, dict) else {}


def extract_method(data):
    value = extract_first(data, ["method", "request_method", "api_request_type"])
    return METHODS.get(value, str(value or "GET").upper())


def extract_headers(data):
    raw = extract_first(data, ["headers", "request_headers", "api_request_headers"]) or {}
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, list):
        return {item.get("name") or item.get("key"): item.get("value") for item in raw if isinstance(item, dict) and (item.get("name") or item.get("key"))}
    return {}


def extract_body(data):
    body = extract_first(data, ["body", "request_body", "api_request_body", "raw"])
    return try_json(body) or body if isinstance(body, str) else body


def extract_first(data, keys):
    if not isinstance(data, dict):
        return None
    for key in keys:
        if key in data and data[key] not in (None, ""):
            return data[key]
    for value in data.values():
        if isinstance(value, dict):
            found = extract_first(value, keys)
            if found not in (None, ""):
                return found
    return None


def report_path(project_dir, prefix):
    reports = os.path.join(project_dir, "api-tests", "eolink", "reports")
    os.makedirs(reports, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return os.path.join(reports, f"{prefix}-{stamp}.json")


def ensure_dirs(project_dir):
    root = os.path.join(project_dir, "api-tests", "eolink")
    paths = {
        "root": root,
        "cases": os.path.join(root, "cases"),
        "reports": os.path.join(root, "reports"),
    }
    for path in paths.values():
        os.makedirs(path, exist_ok=True)
    return paths


def load_json(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"JSON file not found: {path}")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_optional_json(path):
    return load_json(path) if path else None


def write_json(path, value):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(value, fh, ensure_ascii=False, indent=2)


def resolve_project_path(project_dir, path):
    if not path or os.path.isabs(path):
        return path
    return os.path.join(project_dir, path)


def resolve_target_config(config, target_name):
    target = (config.get("targets") or {}).get(target_name, {})
    base_url = (target.get("base_url") or config.get("base_url") or "").rstrip("/")
    return target, base_url


def join_url(base_url, path):
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return urllib.parse.urljoin(f"{base_url}/", path.lstrip("/"))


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
    if "/openapi" in path:
        return "openapi"
    if "/admin" in path:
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
    profile = (config.get("auth_profiles") or {}).get(auth_type, default_auth_profile(auth_type))
    if not profile:
        return {}
    if profile.get("value"):
        return {profile.get("header") or "Authorization": profile["value"]}
    token = profile.get("token")
    if not token:
        return {}
    scheme = profile.get("scheme", "")
    return {profile.get("header") or "Authorization": f"{scheme + ' ' if scheme else ''}{token}"}


def default_auth_profile(auth_type):
    defaults = {
        "openapi": {"header": "Authorization", "scheme": "Bearer", "token": "{{open_api_token}}"},
        "admin": {"header": "Authorization", "scheme": "Bearer", "token": "{{admin_api_token}}"},
        "store": {"header": "Authorization", "scheme": "Bearer", "token": "{{store_api_token}}"},
        "public": {},
    }
    return defaults.get(auth_type, {})


def try_json(text):
    try:
        return json.loads(text) if text else None
    except json.JSONDecodeError:
        return None


def redact_headers(headers):
    return {key: ("***" if key.lower() in {"authorization", "eo-secret-key", "cookie"} else value) for key, value in headers.items()}


def slugify(value):
    text = str(value or "case").strip().lower()
    text = text.replace("\\", "-").replace("/", "-")
    text = re.sub(r"[^a-z0-9_-]+", "-", text)
    text = re.sub(r"-{2,}", "-", text).strip("-")
    return text or "case"


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)
