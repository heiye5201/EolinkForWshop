# test_case_add

接口：

```text
POST /v2/api_studio/management/test_case/add
```

## 采集说明

- 该文档整理自你提供的分享页：
  `https://www.eolink.com/share/inside/2NSJV3/api/2921914/detail/54032405`
- 分享页 HTML 本身不直接下发接口详情，实际内容来自前端异步请求
- 额外结合了 Eolink 前端 bundle 中的测试用例编辑逻辑，以及当前仓库 `skills/eolink-api-test/scripts/eolink_test_runner.py` 里对请求模型的生成方式
- 因此下面内容以“平台前端真实字段 + 当前仓库已验证字段别名”为主，适合继续扩展 skill，不是官方原文逐字转录

## 用途

- 在已有 API 文档下新增一个平台测试用例
- 固化请求参数、预期结果、测试场景和调试配置

## 前置条件

- 已拿到 `space_id`
- 已拿到 `project_id`
- 已拿到 `api_id`

常见前置调用：

```text
GET /v2/api_studio/management/test_case/get_list
GET /v2/api_studio/management/test_case/get_info
```

## 常见关键字段

核心主键与名称：

- `space_id`
- `project_id`
- `api_id`
- `case_name`
- `priority`
- `tags`

请求基础信息：

- `case_data`
- `case_data.url`
- `case_data.request_type`
- `case_data.api_request_type`
- `case_data.api_request_param_json_type`
- `case_data.headers`
- `case_data.params`
- `case_data.url_param`
- `case_data.restful_param`
- `case_data.raw`
- `case_data.script`

常见补充字段：

- `advanced_setting`
- `status_code_verification`
- `response_result_verification`
- `response_time_verification`
- `response_header_verification`
- 前置脚本、后置脚本字段

## 请求结构整理

结合你已经整理好的 Body 描述，这个接口的主体应理解为“测试用例总对象 + case_data 请求定义 + 多类断言设置”，结构更接近下面这样：

```json
{
  "space_id": "space-o74jhl",
  "project_id": 123456,
  "api_id": 54032405,
  "case_name": "正常新增场景",
  "priority": "P0",
  "tags": ["smoke"],
  "case_data": {
    "url": "/api/admin/users",
    "request_type": 2,
    "api_request_type": 0,
    "api_request_param_json_type": 0,
    "message_encoding": "utf-8",
    "headers": [
      {
        "header_name": "Content-Type",
        "header_value": "application/json",
        "checkbox": "1"
      }
    ],
    "params": [
      {
        "param_type": "0",
        "param_key": "name",
        "param_info": "张三",
        "checkbox": "1",
        "child_list": []
      }
    ],
    "url_param": [],
    "restful_param": [],
    "script": {
      "before": "",
      "after": ""
    }
  },
  "advanced_setting": {
    "request_redirect": 1,
    "check_ssl": 0
  },
  "status_code_verification": {
    "check_status": true,
    "status_code": "200"
  }
}
```

这里的重心不是 `request_info` / `body_params` 那套通用文档模型，而是你下面已经列清楚的 `case_data` 嵌套结构。

## Body 请求参数理解
| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| space_id | [string] | `是` | 空间ID |
| project_id | [string] | `是` | 项目ID |
| api_id | [int] | `是` | api文档ID |
| priority | [string] | `-` | 优先级，越小优先级越高（P0 至 P9） |
| case_name | [string] | `是` | 测试用例名称 |
| tags | [array] | `-` | 标签-含有,标签会被忽略 |
| case_data | [object] | `-` | 测试用例数据 |
| advanced_setting | [object] | `-` | 高级设置 |
| status_code_verification | [object] | `-` | http状态码断言 |
| response_result_verification | [object] | `-` | 响应体断言 |
| response_time_verification | [object] | `-` | 响应时间断言 |
| response_header_verification | [object] | `-` | 响应头断言 |

### case_data 测试用例数据

| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| url | [string] | `-` | 测试用例URL |
| request_type | [int] | `-` | 请求体类型 (0:form-data;1:raw;2:json;3:xml) |
| raw | [string] | `-` | raw请求头的内容 |
| api_request_type | [string] | `-` | 请求动词/类型，http请求类型必填(0:POST;1:GET;2:PUT;3:DELETE;4:HEAD;5:OPTIONS;6:PATCH) |
| api_request_param_json_type | [number] | `-` | 请求体 JSON根类型 |
| message_encoding | [string] | `-` | 报文编码格式(utf-8,gbk) |
| server_host | [string] | `-` | 目标地址，HSF、DUBBO、gRPC必填 |
| interface_name | [string] | `-` | API调用名称，HSF、DUBBO、gRPC必填 |
| method_name | [string] | `-` | 方法名，HSF、DUBBO、gRPC必填 |
| version | [string] | `-` | 版本号，HSF、DUBBO必填 |
| group | [string] | `-` | 服务分组，HSF、DUBBO必填 |
| app_name | [string] | `-` | 应用名称，HSF、DUBBO必填 |
| headers | [array-object] | `-` | 头部参数 |
| headers.header_name | [string] | `-` | 参数名 |
| headers.header_value | [string] | `-` | 参数值 |
| headers.checkbox | [string] | `-` | 复选框 |
| params | [array-object] | `-` | 请求体数据 |
| params.param_type | [string] | `-` | 参数类型 (0:string;8:boolean;12:array;13:object;14:number;15:null)|
| params.param_key | [string] | `-` | 参数名 |
| params.child_list | [array - string ] | `-` | 子字段信息 |
| params.checkbox | [string] | `-` | 复选框 |
| params.param_info | [string] | `-` | 参数值 |
| url_param | [array-object] | `-` | query参数数据 |
| url_param.param_key | [string] | `-` | 参数名 |
| url_param.param_info | [string] | `-` | 参数值 |
| url_param.checkbox | [string] | `-` | 复选框 |
| restful_param | [array-object] | `-` | rest参数 |
| restful_param.param_key | [string] | `-` | 参数名 |
| restful_param.param_info | [string] | `-` | 参数值 |
| restful_param.checkbox | [string] | `-` | 复选框 |
| script | [object] | `-` | 脚本 |
| script.before | [string] | `-` | 前置脚本内容 |
| script.after | [string] | `-` | 后置脚本内容 |

### advanced_setting 高级设置
| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| request_redirect | [number] | `-` | 自动跟随重定向请求 |
| check_ssl | [number] | `-` | 校验SSL证书 |
| send_eo_token | [number] | `-` | 发送Eolink token 头部 |
| send_nocache_token | [number] | `-` | 发送 no-cache 头部 |

### status_code_verification http状态码断言

| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| check_status | [boolean] | `-` | 是否校验 |
| status_code | [string] | `-` | 要校验的http状态码 |

### response_result_verification 响应体断言

| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| check_status | [boolean] | `-` | 是否校验响应结果 |
| param_match | [string] | `-` | 校验方式 |
| match_rule | [array] | `-` | 校验规则   全文/正则匹配则传字符串 |
| match_rule.param_type | [string] | `-` | 参数类型 |
| match_rule.param_key | [string] | `-` | 参数名 |
| match_rule.child_list | [array] | `-` | 子字段 |
| match_rule.check_exist | [boolean] | `-` | 是否必含 |
| match_rule.check_param_type | [string] | `-` | 是否校验 |
| match_rule.param_info | [string] | `-` | 期望结果 |
| match_rule.match_rule | [string] | `-` | 校验规则 |
| match_rule.param_name | [string] | `-` | 说明 |

match_rule.match_rule 参数类型可选的值
- 0 表示 `不校验`
- 1 表示 `值-等于`
- 2 表示 `值-不等于`
- 3 表示 `值-大于`
- 4 表示 `值-小于`
- 5 表示 `正则匹配`
- 6 表示 `长度-等于`
- 7 表示 `长度-不等于`
- 8 表示 `长度-大于`
- 9 表示 `长度-小于`
- 10 表示 `值-包含`
- 11 表示 `值-大于等于`
- 12 表示 `值-小于等于`

### response_time_verification 响应时间断言

| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| check_status | [boolean] | `-` | 是否校验 |
| project_timeout_setting | [string] | `-` | 超时设置 (project:跟随项目全局时间设置;customize:自定义)|
| timeout_limit | [number] | `-` | 时间限制 |
| timeout_limit_type | [string] | `-` | 计时设置(totalTime:请求总时间;firstByte:首字节返回时间) |


### response_header_verification 响应头断言
| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| check_status | [boolean] | `-` | 是否校验 |
| match_rule | [array] | `-` | 校验规则 |
| match_rule.header_name | [string] | `-` | 参数名称 |
| match_rule.header_value | [string] | `-` | 参数值 |
| match_rule.check_exist | [boolean] | `-` | 是否必含 |
| match_rule.match_rule | [int] | `-` | 校验内容(0:无；1：等于；2:不等于) |


## 字段分层约定

按你当前文档里的 Body 结构，这个接口建议分四层理解：

- 第一层：用例基本信息
  `space_id`、`project_id`、`api_id`、`priority`、`case_name`、`tags`
- 第二层：请求定义
  `case_data`
- 第三层：执行行为开关
  `advanced_setting`
- 第四层：断言定义
  `status_code_verification`、`response_result_verification`、`response_time_verification`、`response_header_verification`

也就是说，这个接口更像“完整测试用例保存接口”，而不是单纯的请求参数保存接口。

## 可直接参考的字段映射

如果后续在 skill 里实现 `test-case-add`，建议直接按你这份 Body 描述构造 payload，不要再套当前仓库里 `api-create` 使用的那套通用 API 文档字段模型。

当前更值得直接参考的是这些对象内字段：

- `case_data.headers[].header_name`
- `case_data.headers[].header_value`
- `case_data.params[].param_type`
- `case_data.params[].param_key`
- `case_data.params[].param_info`
- `case_data.params[].child_list`
- `case_data.url_param[].param_key`
- `case_data.url_param[].param_info`
- `case_data.restful_param[].param_key`
- `case_data.restful_param[].param_info`
- `case_data.script.before`
- `case_data.script.after`
- `response_result_verification.match_rule`
- `response_header_verification.match_rule`

## 前端行为中可确认的信息

从 Eolink 前端 bundle 能确认到这些事实：

- 分享页测试用例详情页路由为：
  `/share/inside/{shareCode}/api/{groupID}/case/{apiID}`
- 页面查看用例详情时，会调用“项目内”或“分享态”的 `getTestCaseInfo`
- 新增与编辑测试用例分别走：
  `/api/apiManagementPro/TestCase/addTestCase`
  `/api/apiManagementPro/TestCase/editTestCase`
- 前端会把测试用例拆成“基础信息、请求信息、断言、脚本、绑定 API”几个区域组织提交

## body 类型经验

前端对请求体有明显分支，整理如下：

- `case_data.request_type = 0`：`form-data`
- `case_data.request_type = 1`：`raw`
- `case_data.request_type = 2`：`json`
- `case_data.request_type = 3`：`xml`

请求方法使用 `case_data.api_request_type`：

- `0`：`POST`
- `1`：`GET`
- `2`：`PUT`
- `3`：`DELETE`
- `4`：`HEAD`
- `5`：`OPTIONS`
- `6`：`PATCH`

JSON 根类型使用 `case_data.api_request_param_json_type`：

- 常见可按 `0 = object`、`1 = array` 理解

这部分字段名和你下面的 Body 表一致，后续实现时应直接沿用，不建议二次改名。

## 实践约定

- 新增前先调 `get_list` 和 `get_info`，看同一 API 下已有 case 的字段风格
- 如果是补新 case，优先复制已有 case 结构再改名称与参数
- 同一 API 下建议至少区分：正常场景、边界场景、异常场景
- `GET` 请求重点关注 `case_data.url_param`
- `POST/PUT/PATCH` 请求重点关注 `case_data.request_type`、`case_data.params`、`case_data.raw`
- 有路径参数时重点看 `case_data.restful_param`
- 有请求头断言或鉴权场景时重点看 `case_data.headers`
- 如果要保留平台行为一致性，建议完整传：
  `case_data` + `advanced_setting` + 各类 `*_verification`

## 与当前 skill 的关系

- 当前 skill 已支持 `list-cases` 和按 `case_id` 获取详情
- 当前 skill 还没有封装平台“新增测试用例”命令
- 后续如果要扩展平台 case 同步能力，应直接以这个接口为落点
- 落地建议流程：
  `get_list` -> `get_info` -> 组装新增 payload -> `add`
