# Eolink Open API 常见接口路径参考

本文档记录不同 Eolink 版本/部署方式下的 Open API 路径差异，供 skill 在遭遇 404 时参考。

## Eolink Apikit 云版（SaaS）

基础地址：`https://apis.eolink.com/api`

| 功能 | 方法 | 路径 |
|------|------|------|
| 获取/搜索工作空间列表 | POST | `/v2/workspace/workspace/search` |
| 获取环境列表 | POST | `/v2/api_studio/management/project/get_customizeList` |
| 获取项目列表 | POST | `/v2/api_studio/management/project/search` |
| 获取Api文档分组 | POST | `/v2/api_studio/management/api/get_group_list` |
| 添加Api文档分组 | POST | `/v2/api_studio/management/api/add_group` |
| 获取/搜索API（全局搜索、在项目内搜索） | POST | `/v2/api_studio/management/api/search` |
| 新增或修改接口文档 | POST | `/v2/api_studio/management/api/create_or_update_http_api` |
| 获取接口信息(仅获取HTTP协议API) | POST | `/v2/api_studio/management/api/api_info` |
| 添加项目分组 | POST | `/v2/api_studio/management/project/add_group` |
| 获取API测试用例列表（需 `space_id`、`project_id`、`api_id`） | GET | `/v2/api_studio/management/test_case/get_list` |
| 获取测试用例详情 | GET | `/v2/api_studio/management/test_case/get_info` |
| 新增API测试用例 | POST | `/v2/api_studio/management/test_case/add` |
| 编辑API测试用例接口 | POST | `/v2/api_studio/management/test_case/edit` |
| 批量删除API测试用例 | POST | `/v2/api_studio/management/test_case/delete` |
| 获取/查询 API | POST | `/v2/api_beacon/api/basices` |
| 通过接口ID获取/查询 API 的监控报告列表 | POST | `/v2/api_beacon/api/logs` |
| 获取接口字段/参数详情 | GET | `/v2/api_studio/management/api/get_api` |
| 执行指定API的所有测试用例并获取报告 | POST | `/v2/api_studio/management/api_test_case/execute` |
| 执行指定的场景用例并获取测试报告 | POST | `/v2/api_studio/automated_test/test_case/execute` |
| 执行指定项目内的所有场景用例并获取测试报告 | POST | `/v2/api_studio/automated_test/test_case/execute_all` |
| 添加用例分组（add_group） | POST | `/v2/api_studio/automated_test/test_case/add_group` |
| 获取测试方案列表（get_test_plan） | POST | `/v2/api_studio/automated_test/test_case/get_test_plan` |
| 获取场景用例步骤 | GET | `/v2/api_studio/automated_test/test_case/get` |
| 获取场景用例列表（get_test_case_lists） | GET | `/v2/api_studio/automated_test/test_case/get_test_case_lists` |
| 获取场景用例分组列表（group_list） | POST | `/v2/api_studio/automated_test/test_case/group_list` |
| 获取/搜索指定项目内的场景用例列表（search） | POST | `/v2/api_studio/automated_test/test_case/search` |
| 添加场景用例基本信息（add） | POST | `/v2/api_studio/automated_test/test_case/add` |
| 测试步骤排序 | POST | `/v2/api_studio/automated_test/single_case/sort` |
| 获取单个用例测试步骤完整参数 | GET | `/v2/api_studio/automated_test/single_case/get` |
| 添加用例测试步骤（从API文档添加API请求） | POST | `/v2/api_studio/automated_test/single_case/add_by_api_doc` |
| 添加用例测试步骤（添加api请求） | POST | `/v2/api_studio/automated_test/single_case/add` |
| 编辑场景用例基本信息 | PUT | `/v2/api_studio/automated_test/test_case/edit` |
| 编辑用例测试步骤（编辑api请求） | PUT | `/v2/api_studio/automated_test/single_case/edit` |
| 执行指定项目内的所有场景用例并获取测试报告 | POST | `/v2/api_studio/automated_test/test_case/execute_all` |
| 执行指定的场景用例并获取测试报告 | POST | `/v2/api_studio/automated_test/test_case/execute` |
| 删除用例 | DEL | `/v2/api_studio/automated_test/test_case/delete` |
| 删除测试步骤 | DEL | `/v2/api_studio/automated_test/single_case/delete` |


认证方式：请求 Header 中加入 `Eo-Secret-Key: {API_KEY}`

## 创建或编辑接口前必须先拿到的 3 个 ID

在调用 `/v2/api_studio/management/api/create_or_update_http_api` 之前，通常需要先拿到：

- `space_id`
- `project_id`
- `group_id`

推荐按下面的顺序获取。

### 1. 通过工作空间接口获取 `space_id`

接口：

```text
POST /v2/workspace/workspace/search
```

用途：

- 获取当前账号可见的工作空间列表
- 根据工作空间名称筛选目标空间
- 从返回结果中取出对应的 `space_id`

### 2. 通过项目接口获取 `project_id`

接口：

```text
POST /v2/api_studio/management/project/search
```

前置条件：

- 已拿到 `space_id`

用途：

- 在指定 `space_id` 下查询项目列表
- 根据项目名称筛选目标项目
- 从返回结果中取出对应的 `project_id`

### 3. 通过分组接口获取 `group_id`

接口：

```text
POST /v2/api_studio/management/api/get_group_list
```

前置条件：

- 已拿到 `space_id`
- 已拿到 `project_id`

用途：

- 查询目标项目下的接口文档分组
- 根据分组名称筛选目标分组
- 从返回结果中取出对应的 `group_id`

### 4. 如果没有分组，先创建分组

接口：

```text
POST /v2/api_studio/management/api/add_group
```

用途：

- 在指定项目下新增接口文档分组
- 创建成功后，通常可从返回结果或再次调用 `get_group_list` 拿到新的 `group_id`

### 5. 拿齐后再创建或编辑接口

接口：

```text
POST /v2/api_studio/management/api/create_or_update_http_api
```

前置条件：

- 已拿到 `space_id`
- 已拿到 `project_id`
- 已拿到 `group_id`

说明：

- 创建接口时通常不带 `api_id`
- 编辑接口时通常需要先通过搜索接口或接口详情接口拿到已有 `api_id`
- 也可以配合下面两个接口做查找和更新判断：

```text
POST /v2/api_studio/management/api/search
POST /v2/api_studio/management/api/api_info
```

这 3 个关键接口的详细说明已拆到单独文件：

```text
references/create-or-update-http-api.md
references/add-test-case.md
references/edit-test-case.md
```

## 获取测试用例详情判断请求方法

`/api/v2/api_studio/management/test_case/get_info`

| 字段 | 值 | 意思 |
|------|----|------|
| `api_request_type` | `0` | POST |
| `api_request_type` | `1` | GET |
| `api_request_type` | `2` | PUT |
| `api_request_type` | `3` | DELETE |

## Eolink 私有部署版（On-Premise）

基础地址视部署情况而定，路径前缀通常为 `/api/` 或 `/openapi/`。

常见差异：

- 部分版本使用 `Authorization: Bearer {token}` 代替 `Eo-Secret-Key`
- 部分版本路径为 `/openapi/v1/project/apis`
- 如遇问题请让用户在 Eolink 控制台 → 账户设置 → Open API 页面查看实际的 curl 示例

## 获取 API Key 的方式

1. 登录 Eolink 平台
2. 点击右上角头像 → **账户设置**
3. 找到 **Open API** 或 **API Key** 选项
4. 创建并复制 API Key

## 关于 `space_id` 的补充说明

旧经验里也可能通过浏览器地址辅助判断 `space_id`，例如：

```text
https://space-o74jhl.w.eolink.com/
```

其中 `space-o74jhl` 往往就是该工作空间的 `space_id`。

但在自动化脚本里，更推荐直接调用：

```text
POST /v2/workspace/workspace/search
```

从接口返回中稳定获取 `space_id`，再继续查询 `project_id` 和 `group_id`。
