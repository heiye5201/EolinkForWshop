# eolink-api-test

`eolink-api-test` 用于处理 Eolink 相关接口文档和测试能力，覆盖接口搜索、分组管理、平台测试用例管理、本地 case 生成执行、Laravel 文档草稿生成，以及接口创建和同步。

GraphQL 接口不使用这个 Skill，应使用 `graphql-api-test`。

## 目录结构

```text
skills/eolink-api-test/
├── README.md
├── SKILL.md
├── api_test_config.json
├── eolink-api-test-usage.md
├── references/
└── scripts/
```

## 能力边界

- 搜索 Eolink 接口
- 获取或创建 Eolink 接口分组
- 创建 Eolink 用例分组
- 添加 Eolink 场景用例基本信息
- 编辑 Eolink 场景用例基本信息
- 从 API 文档添加 Eolink 场景用例测试步骤
- 列出、新增、编辑平台测试用例
- 根据 Laravel 路由和代码生成本地测试用例
- 根据 Laravel 路由和代码生成接口文档草稿
- 创建或同步 Eolink HTTP 接口
- 执行本地 case 或平台接口测试

详细约束以 [SKILL.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/SKILL.md:1) 和 `references/` 为准。

## 常用命令

在业务项目目录执行，或显式传 `--project-dir`：

```bash
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py init --project-dir /path/to/project
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py search --match 登录
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py group-list --project-dir /path/to/project
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py group-create --project-dir /path/to/project --group-name 用户管理
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py case-group-create --project-dir /path/to/project --group-name 回归用例
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py case-group-create --project-dir /path/to/project --group-name 回归用例 --automated-project-id <project_id>
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py scene-case-add --project-dir /path/to/project --group-id 364475 --name 创建自动折扣 --priority 0
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py scene-case-edit --project-dir /path/to/project --case-id 1118217 --group-id 364475 --name 创建自动折扣 --priority 0
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py scene-step-add-by-api-doc --project-dir /path/to/project --case-id 1118217 --api-id 56498835
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py list-cases --api-id 56427399
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py test-case-add --project-dir /path/to/project --payload-file api-tests/eolink/payloads/add-case.json --api-id 56427399
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py test-case-edit --project-dir /path/to/project --payload-file api-tests/eolink/payloads/edit-case.json --case-id 4103063
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py test-gen --project-dir /path/to/project --path-match /api/admin/users/{id} --method PUT
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py api-create --project-dir /path/to/project --path-match /api/admin/users/{id} --method PUT
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py api-sync --project-dir /path/to/project --path-match /api/admin/users/{id} --method PUT
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/eolink_test_runner.py test-run --case-file /path/to/project/api-tests/eolink/cases
python /../../www/ApiAutoTest/skills/eolink-api-test/scripts/laravel_api_doc_generator.py --project-dir /path/to/project --route "PUT api/users/{id} App\\Http\\Controllers\\UserController@update"
```

## 业务项目产物

默认写入当前业务项目：

```text
api-tests/eolink/
├── api_test_config.json
├── cases/
└── reports/
```

推荐顺序：

1. `init` 初始化配置。
2. `group-list` 或 `group-create` 准备接口分组；需要场景用例目录时用 `case-group-create` 创建用例分组。
3. `test-gen` 生成本地 case。
4. `api-create` 或 `api-sync` 同步接口文档。
5. `test-case-add` 或 `test-case-edit` 处理平台用例。
6. `test-run` 执行测试。

## 配置

推荐项目级配置：

```text
api-tests/eolink/api_test_config.json
```

Skill 目录下的 [api_test_config.json](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/api_test_config.json:1) 是 fallback 配置，不应直接当成业务项目正式配置提交敏感信息。

当前默认路由识别支持：

- OpenAPI：`/openapi/2025-04`、`/openapi`
- Admin：`/api/admin`、`/api/v2/admin`

如果 admin 同时存在多种前缀，`targets.admin.base_url` 应保持根域名，实际请求路径在 case 或文档里保留完整前缀。

## 对话触发示例

```text
$eolink-api-test 创建 GET /api/v2/admin/auto-coupons 自动折扣列表接口
$eolink-api-test 创建 POST /api/v2/admin/auto-coupons 创建自动折扣接口
$eolink-api-test 为 Eolink API 56498889 生成测试用例
```

这类指令的执行说明见 [eolink-api-test-usage.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/eolink-api-test-usage.md:1)。

## 参考文档

- [SKILL.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/SKILL.md:1)
- [eolink-api-test-usage.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/eolink-api-test-usage.md:1)
- [references/eolink-test-contract.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/references/eolink-test-contract.md:1)
- [references/add-case-group.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/references/add-case-group.md:1)
- [references/add-scene-case.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/references/add-scene-case.md:1)
- [references/edit-scene-case.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/references/edit-scene-case.md:1)
- [references/add-scene-step-by-api-doc.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/references/add-scene-step-by-api-doc.md:1)
- [references/eolink-api-paths.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/references/eolink-api-paths.md:1)
- [references/laravel-api-doc-contract.md](/Users/jiweijian/Public/Docker/laradock/www/ApiAutoTest/skills/eolink-api-test/references/laravel-api-doc-contract.md:1)
