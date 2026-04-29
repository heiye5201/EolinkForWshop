# create_or_update_http_api

接口：

```text
POST /v2/api_studio/management/api/create_or_update_http_api
```

认证：

```text
Header: Eo-Secret-Key: {API_KEY}
Content-Type: application/json
```

## 用途

- 在 Eolink 平台创建新的 HTTP API 文档
- 更新已有 HTTP API 文档
- 给后续测试用例、接口调试、接口目录管理提供基础文档对象

## 前置条件

- 已拿到 `space_id`
- 已拿到 `project_id`
- 已拿到 `group_id`
- 编辑已有接口时，通常还需要先拿到 `api_id`

常见前置调用：

```text
POST /v2/workspace/workspace/search
POST /v2/api_studio/management/project/search
POST /v2/api_studio/management/api/get_group_list
POST /v2/api_studio/management/api/search
POST /v2/api_studio/management/api/api_info
```

## 常见关键字段

- `space_id`
- `project_id`
- `group_id`
- `api_id`
- `api_name`
- `api_url`
- `api_request_type`
- `api_protocol`
- `api_status`
- `starred`
- `api_success_mock`
- `api_failure_mock`
- `api_request_param_type`
- `api_request_param_json_type`
- `api_request_param`
- `api_success_status_code`
- `api_result_param`

## 请求 demo

下面这个示例是当前项目里已经验证可用的一种请求格式，适合用于“创建或编辑 HTTP API 文档”：

```bash
curl --location 'https://apis.eolink.com/api/v2/api_studio/management/api/create_or_update_http_api' \
--header 'Eo-Secret-Key: {API_KEY}' \
--header 'Content-Type: application/json' \
--data '{
  "space_id": "space-o74jhl",
  "project_id": "Up9smF8c6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "group_id": "3368144",
  "api_id": "56494665",
  "api_name": "优惠券列表2",
  "api_url": "/api/admin/coupons",
  "api_request_type": "post",
  "api_protocol": "http",
  "api_request_param_type": "form-data",
  "api_request_param_json_type": "array",
  "api_request_raw": "{}",
  "api_request_param": [
    {
      "param_key": "page",
      "param_name": "页码",
      "param_type": 0,
      "is_required": 0,
      "default_value": 1,
      "example": 1,
      "description": "页码",
      "param_from": "query"
    },
    {
      "param_key": "limit",
      "param_name": "每页数量",
      "param_type": 0,
      "is_required": 0,
      "default_value": 20,
      "example": 20,
      "description": "每页数量",
      "param_from": "query"
    }
  ],
  "api_success_status_code": "200",
  "api_success_content_type": "application/json",
  "body_params": [],
  "api_result_param": [
    {
      "response_code": 200,
      "response_type": "json",
      "param_json_type": "object",
      "is_default": true,
      "response_name": "成功",
      "param_list": [
        {
          "param_key": "data",
          "param_not_null": 1,
          "param_name": "数据",
          "param_type": 12,
          "child_list": [
            {
              "param_key": "discount_name",
              "param_not_null": 1,
              "param_name": "折扣名称",
              "param_type": 0,
              "param_value": "买2折扣30%",
              "min_length": 12,
              "max_length": 255
            },
            {
              "param_key": "discount_code",
              "param_not_null": 1,
              "param_name": "优惠码",
              "param_type": 0,
              "param_value": "USDF4DS",
              "min_length": 12,
              "max_length": 255
            }
          ]
        },
        {
          "param_key": "links",
          "param_not_null": 1,
          "param_name": "分页",
          "param_type": 13,
          "child_list": [
            {
              "param_key": "first",
              "param_not_null": 1,
              "param_name": "第一页",
              "param_type": 0,
              "param_value": "1",
              "min_length": 12,
              "max_length": 255
            },
            {
              "param_key": "last",
              "param_not_null": 1,
              "param_name": "最后一页",
              "param_type": 0,
              "param_value": "12",
              "min_length": 12,
              "max_length": 255
            }
          ]
        },
        {
          "param_key": "author",
          "param_not_null": 1,
          "param_name": "作者",
          "param_type": 0,
          "param_value": "jwj",
          "min_length": 12,
          "max_length": 255
        }
      ]
    }
  ]
}'
```

## demo 说明

这个 demo 可以直接概括成下面几点：

- 这是“编辑接口”的示例，因为带了 `api_id`
- 如果是“创建接口”，通常去掉 `api_id`
- `api_request_param_type`、`api_request_param_json_type`、`api_request_param` 是请求定义的核心
- `api_result_param` 是响应定义的核心
- `api_success_mock` / `api_failure_mock` 是示例数据，不等同于参数结构定义
- 成功返回结构主要通过 `api_result_param` 描述
- `param_list` 支持基本字段，也支持 `child_list` 描述对象或嵌套结构

## 字段理解

建议按下面方式理解这份请求体：

- 基础定位字段：
  `space_id`、`project_id`、`group_id`、`api_id`
- 接口基础信息：
  `api_name`、`api_url`、`api_request_type`、`api_protocol`、`api_status`、`starred`
- 请求参数定义：
  `api_request_param_type`、`api_request_param_json_type`、`api_request_param`
- 示例与调试数据：
  `api_success_mock`、`api_failure_mock`
- 成功返回定义：
  `api_success_status_code`、`api_result_param`

也就是说，这个接口的核心是“接口基础信息 + 请求参数结构 + 返回体结构”，不是以 `request_info/body_params/result_info` 那套别名结构为主。

## Body 请求参数理解

| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| space_id | [string] | `是` | 空间ID(浏览器的spaceKey参数值) |
| project_id | [string] | `是` | 项目ID(浏览器的projectHashKey参数值) |
| api_id | [int] | `-` | 接口ID(如果是新增接口则不需要填,在获取接口列表接口有返回) |
| api_protocol | [string] | `-` | 请求协议(http、https、ws、wss) |
| api_url | [string] | `是` | 接口url |
| api_request_type | [string] | `-` | 接口请求方式(post、get、put、delete、options、head、patch) |
| api_status | [string] | `-` | 接口状态 (enable:启用;planning:设计中;abandon:弃用;dev:开发)|
| group_id | [string] | `是` | 接口分组ID |
| starred | [string] | `-` | 星标状态(starred、remove_star) |
| api_success_mock | [string] | `-` | 成功mock示例 |
| api_failure_mock | [string] | `-` | 失败mock示例 |
| api_request_param_type | [string] | `-` | 请求体类型(form-data、raw、json、xml、binary) |
| api_request_param | [array] | `-` | 请求参数 |
| api_success_status_code | [string] | `-` | 成功状态码状态 |
| api_request_param_json_type | [string] | `-` | json请求体的json根类型(object、array) |
| api_result_param | [array] | `-` | 返回体信息-多返回体|


#### 其中请求参数（api_request_param） 字段描述

| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| param_not_null | [string] | `-` | 是否必填 |
| param_type | [string] | `-` | 参数类型 |
| param_name | [string] | `-` | 参数说明 |
| param_key | [string] | `-` | 参数名 |
| param_value | [string] | `-` | 参数示例 |
| param_limit | [string] | `-` | 参数限制 |
| param_note | [string] | `-` | 备注 |
| param_value_list | [array] | `-` | 参数值可能性 |
| default | [string] | `-` | 默认值 |
| child_list | [array] | `-` | 子列表和父级得参数是一样的 |
| min_length | [int] | `-` | 最小长度 |
| max_length | [int] | `-` | 最大长度 |
| min_value | [int] | `-` | 最小值 |
| max_value | [int] | `-` | 最大值 |

##### 参数值可能性 (param_value_list) 
| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| param_type | [string] | `-` | 参数类型 |
| value | [string] | `-` | 值 |
| value_description | [string] | `-` | 描述 |

param_type 参数类型可选的值
- 0 表示 `string`
- 1 表示 `file`
- 2 表示 `json`
- 3 表示 `int`
- 4 表示 `float`
- 5 表示 `double`
- 6 表示 `date`
- 7 表示 `datetime`
- 8 表示 `byte`
- 9 表示 `boolean`
- 10 表示 `short`
- 11 表示 `long`
- 12 表示 `array`
- 13 表示 `object`
- 14 表示 `number`
- 15 表示 `null`
- `char` 表示 `char`

#### 返回体信息（api_result_param） 字段描述

| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| response_id | [string] | `-` | 返回体ID-更新时可传 |
| response_code | [number] | `-` | 返回状态码 200 |
| response_name | [string] | `-` | 返回体名称 |
| response_type | [string] | `-` | 返回体类型(json、xml、binary、raw) |
| raw | [string] | `-` | 文本数据-类型为raw需填 |
| param_json_type | [string] | `-` | 返回体Json最外层类型(object、array) |
| is_default | [boolean] | `-` | 设置为默认 |
| binary | [string] | `-` | 二进制数据-类型为binary需填 |
| param_list | [array] | `-` | 参数列表-类型为json/xml需填 |

##### 参数列表（param_list） 字段描述
| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| param_not_null | [string] | `-` | 是否必填 |
| param_type | [string] | `-` | 参数类型 |
| param_name | [string] | `-` | 参数说明 |
| param_key | [string] | `-` | 参数名 |
| param_value | [string] | `-` | 参数示例 |
| param_limit | [string] | `-` | 参数限制 |
| param_note | [string] | `-` | 备注 |
| param_value_list | [array] | `-` | 参数值可能性 |
| default | [string] | `-` | 默认值 |
| child_list | [array] | `-` | 子列表和父级得参数是一样的 |
| min_length | [int] | `-` | 最小长度 |
| max_length | [int] | `-` | 最大长度 |
| min_value | [int] | `-` | 最小值 |
| max_value | [int] | `-` | 最大值 |

##### 参数值可能性 (param_value_list) 
| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| param_type | [string] | `-` | 参数类型 |
| value | [string] | `-` | 值 |
| value_description | [string] | `-` | 描述 |

## 文档生成建议

如果后续让脚本生成创建接口 payload，建议默认遵循这套规则：

- 查询参数、Body 参数、路径参数、Header 参数，都统一进入 `api_request_param`
- 参数位置优先通过参数项自身字段表达，不要再以 `request_info` 作为主结构
- 无 body 参数时，不需要为了兼容旧模型再额外强调 `body_params`
- 成功响应优先生成 `api_result_param`
- 对嵌套对象或分页结构，优先使用 `child_list`
- 更新已有接口时带 `api_id`，新建接口时不带

## 实践约定

- 创建时通常不带 `api_id`
- 编辑时通常先 `search` 或 `api_info`，再带 `api_id` 更新
- `GET` 列表接口通常把分页、筛选字段直接组织进 `api_request_param`
- `POST/PUT/PATCH` JSON 接口重点关注：
  `api_request_param_type=json`、`api_request_param_json_type`、`api_request_param`
- `form-data` / `raw` / `xml` / `binary` 也优先围绕你下面这份 Body 定义里的主字段组织
- 如果后续需要兼容旧版本字段，再额外补别名；但主叙述应以当前 Body 表里的字段为准

## 与当前 skill 的关系

- `api-create` 最终调用这个接口
- `api-sync` 最终也调用这个接口
- `api-create` 不主动查重
- `api-sync` 会先查已有接口，命中则更新，未命中则创建
