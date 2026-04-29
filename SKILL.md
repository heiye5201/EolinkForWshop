---
name: eolink-api-test
description: Eolink API 测试 Skill。只处理 Eolink 接口搜索、用例列表、用例执行；不处理 GraphQL。
---

# Eolink API Test Skill

## 边界

本 Skill 处理 Eolink 相关能力，包括：

- 初始化项目级配置：`python scripts/eolink_test_runner.py init`
- 搜索 Eolink 接口：`python scripts/eolink_test_runner.py search`
- 获取 Eolink 接口分组：`python scripts/eolink_test_runner.py group-list`
- 创建 Eolink 接口分组：`python scripts/eolink_test_runner.py group-create`
- 创建 Eolink 用例分组：`python scripts/eolink_test_runner.py case-group-create`
- 添加 Eolink 场景用例基本信息：`python scripts/eolink_test_runner.py scene-case-add`
- 编辑 Eolink 场景用例基本信息：`python scripts/eolink_test_runner.py scene-case-edit`
- 从 API 文档添加 Eolink 场景用例测试步骤：`python scripts/eolink_test_runner.py scene-step-add-by-api-doc`
- 列出 Eolink 接口用例：`python scripts/eolink_test_runner.py list-cases`
- 新增 Eolink 平台测试用例：`python scripts/eolink_test_runner.py test-case-add`
- 编辑 Eolink 平台测试用例：`python scripts/eolink_test_runner.py test-case-edit`
- 根据代码或接口定义生成本地测试用例：`python scripts/eolink_test_runner.py test-gen`
- 执行 Eolink 用例：`python scripts/eolink_test_runner.py test-run`
- 根据 Laravel 路由和代码生成接口文档草稿：`python scripts/laravel_api_doc_generator.py`
- 创建 Eolink 接口：`python scripts/eolink_test_runner.py api-create`
- 同步 Eolink 接口：`python scripts/eolink_test_runner.py api-sync`

脚本路径相对本 `SKILL.md` 所在目录。执行时先解析本 Skill 目录，再使用脚本的绝对路径。

不要调用或引用 GraphQL Skill 的脚本。

Eolink 中生成、整理、补充的接口文档内容统一使用中文，包括：

- 接口名称
- 参数说明
- 返回说明
- 示例文案
- 备注和 warning 的人工整理结果

但脚本、JSON、Python 结构字段名保持英文，不要把 `.py` 输出字段改成中文。

默认产物写入当前业务项目目录，例如：

```text
/../../www/wshop/wshop/platform/api-tests/eolink/reports/
```

## 执行导向

场景用例相关动作按这个顺序执行：

1. 先建用例分组，确认 `group_id`
2. 再建场景用例基本信息，确认 `case_id`
3. 再按需编辑场景用例基本信息
4. 从 API 文档补 API 请求步骤，确认新增步骤的 `conn_id`
5. 如果用户指定请求参数、请求头、请求体或断言，再用 `single_case/get` 获取完整步骤参数后调用 `single_case/edit` 修改步骤

只改名称、分组、优先级或描述时，直接执行 `scene-case-edit`，不要先重复新建场景用例。

只补 API 步骤时，直接执行 `scene-step-add-by-api-doc`，不要混入场景基本信息修改。

补完 API 步骤后需要改步骤参数时，不要根据 `test_case/get` 返回的 `single_case_list` 摘要字段拼 payload。正确流程是：先用 `test_case/get` 定位 `conn_id`，再用 `GET /v2/api_studio/automated_test/single_case/get` 读取 `single_case_info`，以 `single_case_info` 作为 `single_case/edit` 的 `data` 原始值，只改用户指定字段，其他字段原样保留。

## 详细规则

`SKILL.md` 只保留能力入口、命令和配置约定。
更细的字段说明、OpenAPI 参数结构、Laravel 文档草稿约束，统一以下列 reference 为准：

```text
references/eolink-test-contract.md
references/laravel-api-doc-contract.md
references/laravel-query-builder-doc-generation.md
references/laravel-write-api-doc-generation.md
references/eolink-api-paths.md
references/create-or-update-http-api.md
references/add-test-case.md
references/edit-test-case.md
references/add-case-group.md
references/add-scene-case.md
references/edit-scene-case.md
references/add-scene-step-by-api-doc.md
```

## 常用命令

初始化配置：

```bash
python scripts/eolink_test_runner.py init
python scripts/eolink_test_runner.py init --force
```

搜索接口与分组：

```bash
python scripts/eolink_test_runner.py search --match 登录
python scripts/eolink_test_runner.py group-list
python scripts/eolink_test_runner.py group-create --group-name 用户管理
python scripts/eolink_test_runner.py case-group-create --group-name 回归用例
python scripts/eolink_test_runner.py case-group-create --group-name 回归用例 --automated-project-id <project_id>
python scripts/eolink_test_runner.py scene-case-add --group-id 364475 --name 创建自动折扣 --priority 0
python scripts/eolink_test_runner.py scene-case-edit --case-id 1118217 --group-id 364475 --name 创建自动折扣 --priority 0
python scripts/eolink_test_runner.py scene-step-add-by-api-doc --case-id 1118217 --api-id 56498835
```

列出与执行用例：

```bash
python scripts/eolink_test_runner.py list-cases --api-id 56427399
python scripts/eolink_test_runner.py test-case-add --payload-file api-tests/eolink/payloads/add-case.json --api-id 56427399
python scripts/eolink_test_runner.py test-case-edit --payload-file api-tests/eolink/payloads/edit-case.json --case-id 4103063
python scripts/eolink_test_runner.py test-run --api-id 56427399
python scripts/eolink_test_runner.py test-run --case-id 4103063
python scripts/eolink_test_runner.py test-run --case-file api-tests/eolink/cases
```

生成本地测试用例：

```bash
python scripts/eolink_test_runner.py test-gen \
  --project-dir /path/to/laravel \
  --path-match /api/admin/users/{id} \
  --method PUT

python scripts/eolink_test_runner.py test-gen \
  --project-dir /path/to/laravel \
  --doc-file api-tests/eolink/reports/laravel-api-docs-YYYYMMDD-HHMMSS.json
```

创建或同步接口：

```bash
python scripts/eolink_test_runner.py api-create
python scripts/eolink_test_runner.py api-sync
```

产物默认写入：

```text
api-tests/eolink/api_test_config.json
api-tests/eolink/cases/<case-name>.json
api-tests/eolink/reports/
```

## 创建和同步 Eolink 接口

命令：

```bash
python scripts/eolink_test_runner.py api-create
python scripts/eolink_test_runner.py api-sync
```

当前行为：

- `api-create`：按接口文档草稿创建接口，不主动搜索已有接口
- `api-sync`：先搜索已有接口，找到后带 `api_id` 更新；找不到时创建
- 同步时优先使用 `laravel_api_doc_generator.py` 的输出，也支持 `--doc-file`

详细字段说明见：

```text
references/create-or-update-http-api.md
references/eolink-api-paths.md
```

## 平台测试用例新增与编辑

命令：

```bash
python scripts/eolink_test_runner.py test-case-add
python scripts/eolink_test_runner.py test-case-edit
```

当前行为：

- `test-case-add`：优先读取 `--payload-file`，也支持把单个 `--case-file` 转成平台 body 后提交
- `test-case-edit`：优先读取 `--payload-file`，也支持把单个 `--case-file` 转成平台 body 后提交
- `test-case-add` 需要 `api_id`
- `test-case-edit` 需要 `case_id`
- 遇到折扣、优惠券、订单、库存、价格等会修改业务数据的高风险接口时，默认只生成/新增用例，不执行 `test-run`
- 高风险批量接口应按业务动作拆分独立用例；使用占位 ID 时必须在用例名、标签或描述中标记 `占位ID` / `safe-placeholder`

详细字段说明见：

```text
references/eolink-test-contract.md
references/add-test-case.md
references/edit-test-case.md
```

## Laravel 文档草稿

常用方式：

```bash
python scripts/laravel_api_doc_generator.py \
  --project-dir /path/to/laravel \
  --route "PUT api/admin/users/{id} App\\Http\\Controllers\\Admin\\UserController@update"

python scripts/laravel_api_doc_generator.py \
  --project-dir /path/to/laravel \
  --use-artisan \
  --path-match /api/admin/users \
  --method PUT

python scripts/laravel_api_doc_generator.py \
  --project-dir /path/to/laravel \
  --path-match /api/admin/users/{id} \
  --method PUT \
  --fetch-response
```

输出：

```text
api-tests/eolink/reports/laravel-api-docs-YYYYMMDD-HHMMSS.json
```

详细规则见：`references/laravel-api-doc-contract.md`、`references/laravel-query-builder-doc-generation.md` 和 `references/laravel-write-api-doc-generation.md`

## 配置

推荐项目级配置放在：

```text
api-tests/eolink/api_test_config.json
```

常用结构：

```json
{
  "eolink": {
    "space_url": "https://apis.eolink.com",
    "secret_key": "replace-with-eolink-open-api-key",
    "space_id": "replace-with-space-id",
    "project_id": "replace-with-project-id",
    "automated_project_id": "replace-with-automated-test-project-id-if-needed",
    "api_base_path": "/api"
  },
  "auth_profiles": {
    "openapi": {
      "header": "Authorization",
      "scheme": "Bearer",
      "token": "{{open_api_token}}"
    },
    "admin": {
      "header": "Authorization",
      "scheme": "Bearer",
      "token": "{{admin_api_token}}"
    },
    "store": {
      "header": "Authorization",
      "scheme": "Bearer",
      "token": "{{store_api_token}}"
    },
    "public": {}
  },
  "route_auth": {
    "openapi_patterns": [
      "/openapi"
    ],
    "admin_patterns": [
      "/admin"
    ],
    "store_patterns": [
      "/store"
    ],
    "public_patterns": [
      "/login",
      "/captcha"
    ],
    "default": "public"
  },
  "route_services": {
    "openapi_patterns": [
      "/openapi"
    ],
    "admin_patterns": [
      "/admin"
    ],
    "frontend_patterns": [
      "/api"
    ],
    "default": "frontend"
  },
  "targets": {
    "openapi": {
      "base_url": "https://openapi.example.com",
      "headers": {
        "Accept": "application/json"
      }
    },
    "admin": {
      "base_url": "https://admin-api.example.com",
      "headers": {
        "Accept": "application/json"
      }
    },
    "frontend": {
      "base_url": "https://store-api.example.com",
      "headers": {
        "Accept": "application/json"
      }
    }
  }
}
```

配置读取顺序、完整约束见：`references/eolink-test-contract.md`

## 执行规则

- 用户说“搜索 Eolink 接口”，执行 `python <skill_dir>/scripts/eolink_test_runner.py search`。
- 用户说“获取 Eolink 分组”“列出 Eolink 分组”，执行 `python <skill_dir>/scripts/eolink_test_runner.py group-list`。
- 用户说“创建 Eolink 分组”“新增 Eolink 分组”，执行 `python <skill_dir>/scripts/eolink_test_runner.py group-create --group-name <name>`。
- 用户说“创建 Eolink 用例分组”“新增 Eolink 用例分组”“添加 Eolink 用例分组”，执行 `python <skill_dir>/scripts/eolink_test_runner.py case-group-create --group-name <name>`。
- 用户说“添加 Eolink 场景用例基本信息”“新增 Eolink 场景用例基本信息”，执行 `python <skill_dir>/scripts/eolink_test_runner.py scene-case-add --group-id <group_id> --name <name> --priority 0`。
- 用户说“编辑 Eolink 场景用例基本信息”“更新 Eolink 场景用例基本信息”，执行 `python <skill_dir>/scripts/eolink_test_runner.py scene-case-edit --case-id <case_id> --group-id <group_id> --name <name> --priority 0`。
- 用户说“从 API 文档添加 Eolink 场景用例测试步骤”“添加用例测试步骤”“添加 API 请求步骤”，执行 `python <skill_dir>/scripts/eolink_test_runner.py scene-step-add-by-api-doc --case-id <case_id> --api-id <api_id>`。
- 用户说“初始化 Eolink 配置”“执行 `$eolink-api-test --init`”，执行 `python <skill_dir>/scripts/eolink_test_runner.py init`。
- 用户说“列出 Eolink 用例”，执行 `python <skill_dir>/scripts/eolink_test_runner.py list-cases`。
- 用户说“新增 Eolink 平台测试用例”“创建 Eolink 测试用例”，执行 `python <skill_dir>/scripts/eolink_test_runner.py test-case-add`。
- 用户说“编辑 Eolink 平台测试用例”“更新 Eolink 测试用例”，执行 `python <skill_dir>/scripts/eolink_test_runner.py test-case-edit`。
- 用户说“生成 Eolink 测试用例”“根据代码自动生成测试用例”“根据接口定义自动生成测试用例”，执行 `python <skill_dir>/scripts/eolink_test_runner.py test-gen`。
- 用户说“执行 Eolink 用例/接口测试”，执行 `python <skill_dir>/scripts/eolink_test_runner.py test-run`。
- 用户说“创建 Eolink 接口”，执行 `python <skill_dir>/scripts/eolink_test_runner.py api-create`。
- 用户说“同步 Eolink 接口”，执行 `python <skill_dir>/scripts/eolink_test_runner.py api-sync`。
- 用户说“根据 Laravel 路由生成接口文档”“根据 controller/request 生成文档”，执行 `python <skill_dir>/scripts/laravel_api_doc_generator.py`。
- 如果用户只给请求地址，先按 `--path-match` 在 Laravel 路由里定位，不要求用户先提供 controller。
- `test-gen` 优先从代码生成接口定义；如果给了 `--doc-file`，则直接从接口定义生成 case。
- 本地 `test-run --case-file` 会执行 `api-tests/eolink/cases/*.json`。
- 用户要求“返回结果按真实接口生成”时，追加 `--fetch-response`。
- 目标服务默认按 `route_services` 自动判断，也可显式传 `--target openapi|admin|frontend`。
- 真实请求鉴权按 `route_auth` + `auth_profiles` 自动选择。
- 用户没有特别说明语言时，默认所有 Eolink 文档文案输出中文，但脚本结构字段保持英文。
- 如果只有接口名，先搜索，不猜测 API ID。
- 如果有 `api_id`，直接执行或列出用例。
- 所有 Eolink 文件必须生成在业务项目目录的 `api-tests/eolink/reports/` 下。
- 不要使用 GraphQL endpoint、GraphQL case 或 GraphQL Skill 的脚本。
