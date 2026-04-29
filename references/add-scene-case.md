# add_scene_case

添加 Eolink 自动化测试中的场景用例基本信息。

## 边界

本接口只创建“场景用例基本信息”，例如用例名称、所属用例分组、描述等。

它不负责添加 API 请求步骤。添加步骤应使用：

```text
POST /v2/api_studio/automated_test/single_case/add_by_api_doc
POST /v2/api_studio/automated_test/single_case/add
```

## 接口

```text
POST /v2/api_studio/automated_test/test_case/add
```

认证 Header：

```text
Eo-Secret-Key: <secret_key>
Accept: application/json
```

## 关键结论

- 这是“自动化测试项目”的场景用例，不是接口文档项目里的“API 测试用例”。
- `project_id` 必须使用自动化测试项目 ID；接口文档项目 ID 不适用。
- 所属分组使用自动化测试用例分组 ID，例如 `case-group-create` 返回的 `data`。
- 请求体必须是 JSON body，且业务字段必须放在根字段 `data` 对象中。
- `data.priority` 必填，且必须是整数；推荐默认传 `0`。
- HTTP 200 不代表成功，必须检查响应 JSON 的 `status == "success"`。
- 当前 Eolink SaaS 版本对字段缺失时可能返回 `{"code":"100012","error_info":"internal error"}`，不要把它当成功。
- 当前已验证成功响应：`{"type":"test_case","status":"success","data":1118217}`。

## 请求 Body

根字段：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| space_id | string | 是 | Eolink 空间 ID |
| project_id | string | 是 | 自动化测试项目 ID |
| data | object | 是 | 场景用例基本信息 |

`data` 字段：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| group_id | int | 是 | 自动化测试用例分组 ID |
| case_name | string | 是 | 场景用例名称 |
| priority | int | 是 | 优先级。已验证 `0` 可用 |
| case_desc | string | 否 | 场景用例描述 |

最小成功请求：

```json
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "data": {
    "group_id": 364475,
    "case_name": "创建自动折扣",
    "priority": 0
  }
}
```

成功响应：

```json
{
  "type": "test_case",
  "status": "success",
  "data": 1118217
}
```

常见失败响应：

```json
{
  "code": "100012",
  "error_info": "internal error"
}
```

通常表示字段结构不对，例如没有使用 `data` 包裹。

```json
{
  "type": "validateException",
  "status": "error",
  "error_info": "parameter priority cant be empty",
  "code": "100403"
}
```

通常表示 `data.priority` 缺失。

```json
{
  "type": "validateException",
  "status": "error",
  "error_info": "priority必须是整数",
  "code": "100403"
}
```

通常表示把 `priority` 传成了 `P0` / `P1` 这类字符串。

## CLI

按内置字段创建：

```bash
python scripts/eolink_test_runner.py scene-case-add \
  --group-id 364475 \
  --name 创建自动折扣 \
  --priority 0 \
  --automated-project-id <project_id>
```

指定提交方式：

```bash
python scripts/eolink_test_runner.py scene-case-add \
  --group-id 364475 \
  --name 创建自动折扣 \
  --request-mode json
```

透传完整 payload：

```bash
python scripts/eolink_test_runner.py scene-case-add \
  --payload-file api-tests/eolink/payloads/add-scene-case.json \
  --request-mode json
```

## 内置 payload

未传 `--payload-file` 时，脚本构造：

```json
{
  "space_id": "space-o74jhl",
  "project_id": "<automated_project_id>",
  "data": {
    "group_id": 364475,
    "case_name": "创建自动折扣",
    "priority": 0,
    "case_desc": "可选描述"
  }
}
```

说明：

- 当前 Eolink SaaS 版本要求场景用例基本信息放在 `data` 对象下。
- `priority` 必须是整数；传 `P0` / `P1` 会返回 `priority必须是整数`。
- 如果已有抓包或官方文档中的精确字段，应优先用 `--payload-file` 透传。
- 创建成功后，响应里的用例 ID 才能用于后续添加步骤。
- 后续执行不要再探测 `caseName`、`test_case_name`、`name`、`groupID` 等字段；当前版本已验证字段是 `data.case_name` 和 `data.group_id`。

## 实现要求

- `scene-case-add` 必须先解析自动化测试项目 ID。
- 成功判断必须使用 `response_success()`：HTTP 2xx 且业务 `status == "success"`。
- 不要在此命令里自动追加 API 请求步骤，避免基本信息创建失败时产生半成品步骤。
