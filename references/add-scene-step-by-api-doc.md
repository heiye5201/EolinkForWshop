# add_scene_step_by_api_doc

从 Eolink API 文档添加 API 请求步骤到自动化测试场景用例。

## 执行顺序

已知 `case_id` 和 API 文档 `api_id` 时，直接执行：

```bash
python scripts/eolink_test_runner.py scene-step-add-by-api-doc \
  --case-id 1118217 \
  --api-id 56498835 \
  --api-project-id Up9smF8c6dfa66b4b4ce0934908cd89edd27b3352f93da4 \
  --automated-project-id eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4
```

如果配置中已经写了 `eolink.project_id` 和 `eolink.automated_project_id`，可省略两个项目 ID：

```bash
python scripts/eolink_test_runner.py scene-step-add-by-api-doc \
  --case-id 1118217 \
  --api-id 56498835
```

执行后只看响应 JSON：

- `status == "success"`：成功
- 其他情况：失败，读取 `error_info`

## 边界

本接口只负责在已有场景用例下添加测试步骤，且步骤来源是 API 文档。

前置条件：

- 已创建自动化测试场景用例，并拿到 `case_id`
- 已创建或定位 API 文档，并拿到 API 文档项目的 `api_id`
- 已拿到自动化测试项目 ID

## 接口

```text
POST /v2/api_studio/automated_test/single_case/add_by_api_doc
```

认证 Header：

```text
Eo-Secret-Key: <secret_key>
Accept: application/json
Content-Type: application/json
```

## 关键结论

- 请求体必须是 JSON body。
- 字段放在根 body，不要放到 `data` 对象中。
- `project_id` 是自动化测试项目 ID。
- `api_project_id` 是 API 文档项目 ID。
- `api_id` 必须是数组；传整数会返回 `request body parameter api_id must be array`。
- HTTP 200 不代表成功，必须检查响应 JSON 的 `status == "success"`。
- 后续执行不要再探测字段名；当前版本已验证根字段结构可用。

## 请求 Body

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| space_id | string | 是 | Eolink 空间 ID |
| project_id | string | 是 | 自动化测试项目 ID |
| case_id | int | 是 | 自动化测试场景用例 ID |
| api_id | int[] | 是 | API 文档 ID 数组 |
| api_project_id | string | 是 | API 文档项目 ID |

最小成功请求：

```json
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "case_id": 1118217,
  "api_id": [56498835],
  "api_project_id": "Up9smF8c6dfa66b4b4ce0934908cd89edd27b3352f93da4"
}
```

成功响应：

```json
{
  "status": "success"
}
```

常见失败响应：

```json
{
  "status": "error",
  "error_info": "request body parameter case_id is empty"
}
```

通常表示把字段错误放进了 `data` 对象。

```json
{
  "status": "error",
  "error_info": "request body parameter api_id must be array"
}
```

通常表示 `api_id` 传了整数，必须改为数组。

## 已验证结果

对 `case_id=1118217` 添加 `api_id=56498835` 后，查询：

```text
GET /v2/api_studio/automated_test/test_case/get
```

返回的 `single_case_list` 中出现：

```json
{
  "conn_id": 2549891,
  "case_id": 1118217,
  "api_name": "创建自动折扣",
  "api_uri": "/api/v2/admin/auto-coupons",
  "api_id": 56498835,
  "order_number": 1
}
```

## 实现要求

- 默认 payload 使用根字段，不使用 `data` 包裹。
- 默认把 `--api-id` 转成数组 `[api_id]`。
- `api_project_id` 默认读取配置中的接口文档项目 `eolink.project_id`，也可通过 `--api-project-id` 显式指定。
- 成功判断必须使用 `response_success()`。
- 不要为了兼容去尝试 `data.case_id`、整数 `api_id`、query 或 form；这些都已验证不是当前接口需要的最小成功形态。
