# edit_scene_case

编辑 Eolink 自动化测试场景用例时分为两类操作：

- 编辑场景用例基本信息：名称、分组、优先级、描述。
- 编辑用例测试步骤：场景用例下某一个 API 请求步骤。

两类操作使用不同接口，不要混在一次请求里处理。

# 编辑场景用例基本信息

编辑 Eolink 自动化测试中的场景用例基本信息，例如用例名称、所属用例分组、优先级等。

## 执行顺序

已知场景用例 ID、分组 ID 和名称时，直接执行：

```bash
python scripts/eolink_test_runner.py scene-case-edit \
  --case-id 1118217 \
  --group-id 364475 \
  --name 创建自动折扣 \
  --priority 0 \
  --automated-project-id eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4
```

如果配置中已经写了 `eolink.automated_project_id`，可省略自动化测试项目 ID。

## 边界

本接口只编辑“场景用例基本信息”，例如用例名称、所属用例分组、优先级等。

它不负责编辑 API 请求步骤。

## 接口

```text
PUT /v2/api_studio/automated_test/test_case/edit
```

认证 Header：

```text
Eo-Secret-Key: <secret_key>
Accept: application/json
Content-Type: application/json
```

## 关键结论

- 这是自动化测试项目的场景用例，不是接口文档项目里的 API 测试用例。
- 请求体必须是 JSON body，且业务字段必须放在根字段 `data` 对象中。
- `project_id` 必须使用自动化测试项目 ID。
- `data.case_id` 必填，用于定位已有场景用例。
- `data.priority` 必填，且必须是整数；推荐默认传 `0`。
- HTTP 200 不代表成功，必须检查响应 JSON 的 `status == "success"`。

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
| case_id | int | 是 | 自动化测试场景用例 ID |
| group_id | int | 是 | 自动化测试用例分组 ID |
| case_name | string | 是 | 场景用例名称 |
| priority | int | 是 | 优先级。已验证 `0` 可用 |
| case_desc | string | 否 | 场景用例描述，当前版本可能不回显 |

最小成功请求：

```json
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "data": {
    "case_id": 1118217,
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
  "status": "success"
}
```

## 实现要求

- 默认 payload 使用 `data` 包裹。
- 默认 `priority` 使用整数 `0`。
- 成功判断必须使用 `response_success()`。
- 不要把字段放到根 body；当前版本已验证编辑接口读取 `data.case_id`。

# 编辑用例测试步骤（编辑 API 请求）

编辑场景用例中的某一个 API 请求步骤，例如步骤名称、请求路径、请求方法、请求参数、请求体、执行开关等。

## 边界

本接口只负责编辑“用例测试步骤”中的 API 请求步骤。

它不负责编辑场景用例基本信息。编辑场景用例名称、分组、优先级时，使用上一节的场景用例基本信息编辑接口。

## 接口

```text
PUT /v2/api_studio/automated_test/single_case/edit
```

认证 Header：

```text
Eo-Secret-Key: <secret_key>
Accept: application/json
Content-Type: application/json
```

## 获取步骤编辑参数

编辑前先用下面的只读接口获取单个 API 请求步骤的完整参数：

```text
GET /v2/api_studio/automated_test/single_case/get
```

查询参数：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| space_id | string | 是 | Eolink 空间 ID |
| project_id | string | 是 | 自动化测试项目 ID |
| case_id | int | 是 | 自动化测试场景用例 ID |
| conn_id | int | 是 | 测试步骤连接 ID，从场景用例详情的 `single_case_list[].conn_id` 获取 |

成功响应会返回 `single_case_info`。构造编辑请求时，以 `single_case_info` 为原始步骤数据，放入编辑接口的 `data` 字段后再修改目标字段。

示例响应结构：

```json
{
  "type": "single_case",
  "status": "success",
  "single_case_info": {
    "conn_id": 2549891,
    "case_id": 1118217,
    "case_data": {
      "keep_going": true,
      "headers": [],
      "url": "/api/v2/admin/auto-coupons",
      "url_param": [],
      "params": [],
      "api_request_type": "0",
      "request_type": "2"
    }
  }
}
```

## 执行顺序

1. 如果步骤还没添加，先调用 `POST /v2/api_studio/automated_test/single_case/add_by_api_doc` 从 API 文档添加请求步骤。
2. 查询场景用例详情，确认要编辑的步骤，并记录 `single_case_list[].conn_id`。刚添加步骤时，优先选择最新的 `create_time` 或目标 `api_id` 对应的步骤。
3. 调用 `GET /v2/api_studio/automated_test/single_case/get` 获取该步骤完整参数。
4. 以响应里的 `single_case_info` 作为编辑请求的 `data` 原始值。
5. 只修改用户明确要求变更的字段，例如请求头、请求体参数、断言或执行设置。
6. 其他字段保持原样透传，不做字段名替换、结构压缩或默认值覆盖。
7. 调用 `PUT /v2/api_studio/automated_test/single_case/edit` 保存后，再用 `single_case/get` 二次读取验证。

## 请求 Body

字段处理原则：

- 不要自定义、翻译或重命名字段。
- 不要把 `data.*` 字段提升到根 body。
- 不要为了“精简”删除未修改的请求参数、请求头、请求体、断言、脚本、高级设置等字段。
- 编辑时应以 `single_case/get` 返回的 `single_case_info` 为基准，只改目标字段，其他字段原样保留。
- 字段表中的字段名按当前接口结构记录；实现时按字段名透传，不做结构转换。

字段表：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| space_id | string | 是 | Eolink 空间 ID |
| project_id | string | 是 | 自动化测试项目 ID |
| module | int | `-` | 用例类型 默认普通用例(0:普通用例;1:模板用例) |
| data | object | 是 | 全部数据 |
| data.case_id | int | 是 | 自动化测试场景用例 ID |
| data.conn_id | int | 是 | 测试步骤连接 ID，从 `single_case_list[].conn_id` 获取 |
| data.api_name | string | `-` | 步骤展示名称/API 名称 |
| data.api_uri | string | `-` | API 请求路径 |
| data.judge_setting | string | `-` | 当某一校验规则判断为失败时，依然判断其余规则 |
| data.result_param_json_type | string | `-` | 提取结果的json类型 |
| data.result_param_type | string | `-` | 参数提取方式 |
| data.delay_time | int | `-` | 延迟执行时间（单位毫秒） |
| data.step_type | int | 否 | 步骤类型。API 请求步骤通常为 `0` |
| data.case_code | string | 否 | 用例代码 |
| data.custom_info | object | 否 | 说明 {"caseNote":"说明内容"} |
| data.api_protocol | int | 否 | 协议枚举。已见 `0` 表示 HTTP |
| data.status_code_verification | object | 否 | 状态码验证 |
| data.status_code_verification.check_status | boolean | 否 | 是否检验状态码 |
| data.status_code_verification.status_code | int | 否 | 状态码 |
| data.response_time_verification | object | 否 | 响应时间验证 |
| data.response_time_verification.check_status | boolean | 否 | 是否开启检验超时 |
| data.response_time_verification.project_timeout_setting | string | 否 | 超时设置 |
| data.response_time_verification.timeout_limit | string | 否 | 时间设置（毫秒ms） |
| data.response_time_verification.timeout_limit_type | string | 否 | 计时依据 |
| data.result_param | array - object | 否 | 提取结果参数 |
| data.result_param.param_type | int | 否 | 类型 |
| data.result_param.param_key | string | 否 | 参数名 |
| data.result_param.param_info | string | 否 | 参数描述 |
| data.response_header | array - object | 否 | 提起响应头参数 |
| data.response_header.header_name | string | 否 | 参数 |
| data.response_header.param_name | string | 否 | 描述 |
| data.advanced_setting | object | 否 | 高级设置 |
| data.advanced_setting.request_redirect | int | 否 | 自动跟随请求重定向 |
| data.advanced_setting.check_ssl | int | 否 | 验证 SSL 证书 |
| data.advanced_setting.sende_eo_token | int | 否 | 发送 Eolink Token 头部 |
| data.advanced_setting.send_nocache_token | int | 否 | 发送 no-cache 头部（cache-control：no-cache） |
| data.retry_setting | object | 否 | 重设设置 |
| data.retry_setting.enable | boolean | 否 | 是否重试 |
| data.retry_setting.times | int | 否 | 测试次数 |
| data.retry_setting.interval | int | 否 | 重试间隔，ms |
| data.response_header_verification | object | 否 | 响应头验证 |
| data.response_header_verification.check_status | boolean | 否 | 是否验证 |
| data.response_header_verification.match_rule |  array - object | 否 |  |
| data.response_header_verification.match_rule.header_name | string | 否 | 参数名 |
| data.response_header_verification.match_rule.header_value | string | 否 | 参数值 |
| data.response_header_verification.match_rule.check_exist | int | 否 | 是否必含 |
| data.response_header_verification.match_rule.match_rule | int | 否 | 内容检验(0:无;1:等于 [ = ];2:不等于 [ != ]) |
| data.response_result_verification | object | 否 | 响应体验证 |
| data.response_result_verification.check_status | boolean | 否 | 是否检验结果 |
| data.response_result_verification.param_match | string | 否 | 校验方式 |
| data.response_result_verification.json_result_verification | object | 否 | json |
| data.response_result_verification.json_result_verification.result_type | string | 否 | json结果类型 |
| data.response_result_verification.json_result_verification.match_rule | string | 否 | 数组校验的第几个元素 |
| data.response_result_verification.match_rule | array - object  | 是 |  |
| data.response_result_verification.match_rule.param_key | string | 否 | 参数名 |
| data.response_result_verification.match_rule.param_info | string | 否 | 预期结果 |
| data.response_result_verification.match_rule.match_rule | string | 否 | 内容校验 |
| data.response_result_verification.match_rule.check_exist | string | 否 | 是否必含 |
| data.response_result_verification.match_rule.check_param_type | string | 否 | 是否校验类型 |
| data.response_result_verification.match_rule.param_type | string | 是 | 参数类型 |
| data.response_result_verification.match_rule.child_list | array - string  | 否 | 子字段，字段和父级一样 |
| data.case_data | object | 是 | 请求参数 |
| data.case_data.auth | object | 否 | 权限校验 |
| data.case_data.auth.status | int | 否 | 0：无 1：basicAuth 2：JWt |
| data.case_data.auth.basic_auth | object | 否 | 当status等于1是需要传，反之不需要传 |
| data.case_data.auth.basic_auth.username | string | 否 | 用户名 |
| data.case_data.auth.basic_auth.password | string | 否 | 密码 |
| data.case_data.auth.jwt_auth | object | 否 | 当status等于2是需要传，反之不需要传 |
| data.case_data.auth.jwt_auth.typ | string | 否 | JWT |
| data.case_data.auth.jwt_auth.alg | string | 否 | HS256 |
| data.case_data.auth.jwt_auth.payload | string | 否 | 有效载荷 |
| data.case_data.auth.jwt_auth.secret_salt | string | 否 | 密钥 |
| data.case_data.auth.jwt_auth.position | string | 否 | header |
| data.case_data.auth.jwt_auth.token_name | string | 否 | token name |
| data.case_data.auth.jwt_auth.is_bearer | string | 否 | 使用 Bearer Token，在 token 前加入 Bearer 前缀 |
| data.case_data.headers | array-object | 否 | 请求头部 |
| data.case_data.headers.header_name | string | 否 | 参数名 |
| data.case_data.headers.header_value | string | 否 | 参数值 |
| data.case_data.headers.checkbox | boolean | 否 | 是否选中 |
| data.case_data.restful_param | object | 否 | rest参数 |
| data.case_data.restful_param.param_key | string | 否 | 参数名 |
| data.case_data.restful_param.param_info | string | 否 | 参数值 |
| data.case_data.restful_param.checkbox | boolean | 否 | 是否选中 |
| data.case_data.url_param | object | 否 | query参数 |
| data.case_data.url_param.param_key | string | 否 | 参数名 |
| data.case_data.url_param.param_info | string | 否 | 参数值 |
| data.case_data.url_param.checkbox | boolean | 否 | 是否选中 |
| data.case_data.url | string | 否 | url |
| data.case_data.params | object | 是 | 请求体 |
| data.case_data.params.param_type | string | 是 | 参数类型 |
| data.case_data.params.param_key | string | 是 | 参数名 |
| data.case_data.params.param_info | string | 是 | 参数值 |
| data.case_data.params.checkbox | boolean | 是 | 是否选中 |
| data.case_data.api_request_type | string | 否 | 请求方式 |
| data.case_data.script | object | 否 | 脚本 |
| data.case_data.script.before | string | 否 | 前置脚本 |
| data.case_data.script.after | string | 否 | 后置脚本 |
| data.case_data.keep_going | boolean | 否 | 当前步骤出错或未通过时，依然执行下一个步骤 |
| data.case_data.message_encoding | string | 否 | 报文编码格式 |
| data.case_data.request_type | string | 否 | 请求体类型 |


请求参数、请求头、请求体、断言等字段应以 `single_case/get` 返回的步骤详情结构为准。编辑时保留未修改的原字段，避免把已有步骤配置清空。

请求结构骨架，注意这是结构说明，不是可直接复制执行的完整 JSON：

```text
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "module": 0,
  "data": {
    "case_id": 1118217,
    "conn_id": 2549891,
    "api_name": "创建自动折扣",
    "api_uri": "/api/v2/admin/auto-coupons",
    "judge_setting": "",
    "result_param_json_type": "",
    "result_param_type": "",
    "delay_time": 0,
    "status_code_verification": <沿用原步骤>,
    "response_time_verification": <沿用原步骤>,
    "result_param": <沿用原步骤>,
    "response_header": <沿用原步骤>,
    "advanced_setting": <沿用原步骤>,
    "retry_setting": <沿用原步骤>,
    "response_header_verification": <沿用原步骤>,
    "response_result_verification": <沿用原步骤>,
    "case_data": <沿用原步骤，仅修改目标请求参数/请求头/请求体字段>
  }
}
```

上面的骨架只展示字段层级，不表示可以丢弃未列出的字段。真实请求应从 `single_case_info` 复制完整 `data` 后修改目标字段。

成功响应通常按 Eolink 统一格式判断：

```json
{
  "status": "success"
}
```

## 关键结论

- `project_id` 必须使用自动化测试项目 ID，不是 API 文档项目 ID。
- `conn_id` 是编辑已有步骤的关键 ID，不是 API 文档的 `api_id`。
- `test_case/get` 只用于定位步骤和拿 `conn_id`；编辑参数以 `single_case/get` 返回的 `single_case_info` 为准。
- 编辑前必须先查询现有步骤，确认目标步骤的 `conn_id` 和当前请求配置。
- 请求体使用 JSON body；`space_id`、`project_id`、`module` 放在根 body，步骤业务字段放在 `data`。
- `single_case/get` 返回的空数组字段不一定能直接回传；已遇到 `case_data.auth=[]` 需要按编辑接口结构补为 `{"status": 0}`。
- 已遇到编辑接口要求 `case_data.message_encoding` 必须为 `utf-8`；如果 `single_case/get` 返回为空，编辑前补齐该字段。
- HTTP 200 不代表成功，必须检查响应 JSON 的 `status == "success"`。
- 不要把“编辑场景用例基本信息”和“编辑 API 请求步骤”混成一次动作。
