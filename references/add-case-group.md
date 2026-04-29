# add_case_group

创建 Eolink 自动化测试中的用例分组。

## 接口

```text
POST /v2/api_studio/automated_test/test_case/add_group
```

认证 Header：

```text
Eo-Secret-Key: <secret_key>
Accept: application/json
```

## 关键结论

- 这是“自动化测试项目”的用例分组，不是“接口文档项目”的接口分组。
- `project_id` 必须使用自动化测试项目 ID；接口文档项目 ID 会返回 `cant find project`。
- 当前 Eolink 版本按 URL query 或 form 参数读取 `group_name`，不要用 JSON body 提交。
- HTTP 200 不代表成功，必须检查响应 JSON 的 `status == "success"`。

## 获取自动化测试项目 ID

```text
POST /v2/api_studio/automated_test/project/search
```

请求参数：

| 字段 | 位置 | 必填 | 说明 |
|------|------|------|------|
| space_id | JSON body | 是 | Eolink 空间 ID |

响应示例：

```json
{
  "type": "project",
  "status": "success",
  "result": [
    {
      "project_name": "示例项目",
      "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4"
    }
  ]
}
```

规则：

- 只有一个自动化测试项目时，可以直接使用该 `project_id`。
- 多个自动化测试项目时，必须让用户指定 `--automated-project-id`，不要猜。
- 可把稳定项目 ID 写入配置：`eolink.automated_project_id`。

## 创建用例分组参数

参数使用 query 参数提交：

| 字段 | 位置 | 必填 | 说明 |
|------|------|------|------|
| space_id | query | 是 | Eolink 空间 ID |
| project_id | query | 是 | 自动化测试项目 ID |
| group_name | query | 是 | 用例分组名称 |
| parent_id | query | 否 | 父级用例分组 ID |
| parent_group_id | query | 否 | 父级用例分组 ID，兼容字段 |

请求示例：

```text
POST /v2/api_studio/automated_test/test_case/add_group?space_id=space-o74jhl&project_id=eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4&group_name=营销模块
```

成功响应示例：

```json
{
  "status": "success",
  "data": 364473
}
```

失败响应示例：

```json
{
  "type": "BaseException",
  "status": "error",
  "error_info": "cant find project",
  "code": "200301"
}
```

```json
{
  "type": "validateException",
  "status": "error",
  "error_info": "group_name can not be empty",
  "code": "100403"
}
```

## CLI

```bash
python scripts/eolink_test_runner.py case-group-create --group-name 营销模块
python scripts/eolink_test_runner.py case-group-create --group-name 营销模块 --automated-project-id <project_id>
python scripts/eolink_test_runner.py case-group-create --group-name 子分组 --parent-id <group_id>
```

## 实现要求

- `case-group-create` 先解析 `eolink.automated_project_id` 或 `--automated-project-id`。
- 未提供自动化测试项目 ID 时，调用 `/v2/api_studio/automated_test/project/search`。
- 创建请求必须通过 query 参数传 `group_name`。
- 成功判断必须是 `HTTP 2xx` 且响应 JSON `status == "success"`。
- 不要把接口文档分组 `group_id` 当作用例分组 ID。
