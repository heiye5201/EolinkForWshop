# Eolink 测试契约

本文档用于约束 `skills/eolink-api-test/` 这套脚本的能力边界、输入输出和配置读取规则。

更细的 OpenAPI 字段说明，统一以下列 reference 为准：

- [eolink-api-paths.md](./eolink-api-paths.md)
- [create-or-update-http-api.md](./create-or-update-http-api.md)
- [add-test-case.md](./add-test-case.md)
- [edit-test-case.md](./edit-test-case.md)

## 支持的命令

Eolink 只使用以下命令：

- `python scripts/eolink_test_runner.py init`
- `python scripts/eolink_test_runner.py search`
- `python scripts/eolink_test_runner.py group-list`
- `python scripts/eolink_test_runner.py group-create`
- `python scripts/eolink_test_runner.py case-group-create`
- `python scripts/eolink_test_runner.py scene-case-add`
- `python scripts/eolink_test_runner.py scene-case-edit`
- `python scripts/eolink_test_runner.py scene-step-add-by-api-doc`
- `python scripts/eolink_test_runner.py list-cases`
- `python scripts/eolink_test_runner.py test-case-add`
- `python scripts/eolink_test_runner.py test-case-edit`
- `python scripts/eolink_test_runner.py test-gen`
- `python scripts/eolink_test_runner.py test-run`
- `python scripts/eolink_test_runner.py api-create`
- `python scripts/eolink_test_runner.py api-sync`

脚本路径相对 `skills/eolink-api-test/`。

## 能力边界

这套脚本主要处理 4 类事情：

- 初始化项目级 Eolink 配置
- 查询 Eolink 平台上的接口、分组、测试用例
- 根据 Laravel 文档草稿生成本地测试用例并执行
- 根据 Laravel 文档草稿创建或同步 Eolink 平台接口文档

这套脚本当前不处理：

- GraphQL 测试流程

平台 case 新增/编辑字段以以下文档为准：

- [add-test-case.md](./add-test-case.md)
- [edit-test-case.md](./edit-test-case.md)

## 命令与输出

### 初始化配置

```bash
python scripts/eolink_test_runner.py init
```

输出：

```text
api-tests/eolink/api_test_config.json
```

### 搜索接口

```bash
python scripts/eolink_test_runner.py search --match 登录
```

输出：

```text
api-tests/eolink/reports/eolink-search-YYYYMMDD-HHMMSS.json
```

### 获取分组

```bash
python scripts/eolink_test_runner.py group-list
```

输出：

```text
api-tests/eolink/reports/eolink-group-list-YYYYMMDD-HHMMSS.json
```

### 创建分组

```bash
python scripts/eolink_test_runner.py group-create --group-name 用户管理
```

输出：

```text
api-tests/eolink/reports/eolink-group-create-YYYYMMDD-HHMMSS.json
```

### 创建用例分组

```bash
python scripts/eolink_test_runner.py case-group-create --group-name 回归用例
python scripts/eolink_test_runner.py case-group-create --group-name 子分组 --parent-id 123456
python scripts/eolink_test_runner.py case-group-create --group-name 回归用例 --automated-project-id <project_id>
```

输出：

```text
api-tests/eolink/reports/eolink-case-group-create-YYYYMMDD-HHMMSS.json
```

说明：

- 用例分组属于 Eolink 自动化测试项目，不一定等同于接口文档项目。
- 未传 `--automated-project-id` 时，脚本会查询自动化测试项目；只有一个项目时自动使用，多个项目时要求显式指定。
- Eolink 当前版本的 `add_group` 接口按 URL/form 参数读取 `group_name`，脚本使用 query 参数提交。
- 详细接口契约见 [add-case-group.md](./add-case-group.md)。

### 添加场景用例基本信息

```bash
python scripts/eolink_test_runner.py scene-case-add --group-id 364475 --name 创建自动折扣 --priority 0
python scripts/eolink_test_runner.py scene-case-add --payload-file api-tests/eolink/payloads/add-scene-case.json --request-mode json
```

输出：

```text
api-tests/eolink/reports/eolink-scene-case-add-YYYYMMDD-HHMMSS.json
```

说明：

- 只创建场景用例基本信息，不添加 API 请求步骤。
- 场景用例属于自动化测试项目，详细接口契约见 [add-scene-case.md](./add-scene-case.md)。
- 后续执行必须按 [add-scene-case.md](./add-scene-case.md) 的最小成功请求直接提交，不再探测字段名。

### 编辑场景用例基本信息

```bash
python scripts/eolink_test_runner.py scene-case-edit --case-id 1118217 --group-id 364475 --name 创建自动折扣 --priority 0
python scripts/eolink_test_runner.py scene-case-edit --payload-file api-tests/eolink/payloads/edit-scene-case.json --request-mode json
```

输出：

```text
api-tests/eolink/reports/eolink-scene-case-edit-YYYYMMDD-HHMMSS.json
```

说明：

- 只编辑场景用例基本信息，不编辑 API 请求步骤。
- 编辑接口使用 `PUT`，业务字段放在 `data` 对象下，且必须包含 `data.case_id`。
- 详细接口契约见 [edit-scene-case.md](./edit-scene-case.md)。

### 从 API 文档添加场景用例测试步骤

```bash
python scripts/eolink_test_runner.py scene-step-add-by-api-doc --case-id 1118217 --api-id 56498835
```

输出：

```text
api-tests/eolink/reports/eolink-scene-step-add-by-api-doc-YYYYMMDD-HHMMSS.json
```

说明：

- 该命令把 API 文档接口作为请求步骤添加到已有场景用例。
- `api_id` 必须按数组提交，脚本会自动把单个 `--api-id` 转成 `[api_id]`。
- 详细接口契约见 [add-scene-step-by-api-doc.md](./add-scene-step-by-api-doc.md)。
- 后续执行必须按该文档的根字段 JSON body 直接提交，不再探测 `data.case_id`、query、form 或整数 `api_id`。

### 列出用例

```bash
python scripts/eolink_test_runner.py list-cases --api-id 56427399
```

输出：

```text
api-tests/eolink/reports/eolink-cases-YYYYMMDD-HHMMSS.json
```

这里依赖的 OpenAPI 路径与参数要求，参考：

- [eolink-api-paths.md](./eolink-api-paths.md)

### 新增或编辑平台测试用例

优先使用你手工整理好的平台 body：

```bash
python scripts/eolink_test_runner.py test-case-add \
  --payload-file api-tests/eolink/payloads/add-case.json \
  --api-id 56427399

python scripts/eolink_test_runner.py test-case-edit \
  --payload-file api-tests/eolink/payloads/edit-case.json \
  --case-id 4103063
```

也支持从单个本地 case 文件做基础转换：

```bash
python scripts/eolink_test_runner.py test-case-add \
  --case-file api-tests/eolink/cases/demo.json \
  --api-id 56427399

python scripts/eolink_test_runner.py test-case-edit \
  --case-file api-tests/eolink/cases/demo.json \
  --case-id 4103063
```

输出：

```text
api-tests/eolink/reports/eolink-test-case-add-YYYYMMDD-HHMMSS.json
api-tests/eolink/reports/eolink-test-case-edit-YYYYMMDD-HHMMSS.json
```

字段说明统一参考：

- [add-test-case.md](./add-test-case.md)
- [edit-test-case.md](./edit-test-case.md)

### 生成本地测试用例

根据 Laravel 代码生成：

```bash
python scripts/eolink_test_runner.py test-gen \
  --project-dir /path/to/laravel \
  --path-match /api/admin/users/{id} \
  --method PUT
```

根据接口定义 JSON 生成：

```bash
python scripts/eolink_test_runner.py test-gen \
  --project-dir /path/to/laravel \
  --doc-file api-tests/eolink/reports/laravel-api-docs-YYYYMMDD-HHMMSS.json
```

输出：

```text
api-tests/eolink/cases/<case-name>.json
api-tests/eolink/reports/eolink-test-gen-YYYYMMDD-HHMMSS.json
```

生成的本地 case 结构至少包含：

- `name`
- `target`
- `auth_type`
- `request.method`
- `request.path`
- `request.query`
- `request.json`
- `expected`

### 高风险业务接口用例生成

遇到会修改业务数据的接口时，例如：

- 批量启用/禁用折扣、优惠券、活动
- 删除折扣、优惠券、活动
- 批量修改订单、库存、价格、支付、退款等状态

默认流程必须是：

1. 先用 `list-cases --api-id <api_id>` 查询平台现有用例，避免重复新增。
2. 只生成本地 case JSON，或使用 `test-case-add` 新增平台用例。
3. 不主动执行 `test-run`；如果用户明确要求执行，必须先说明风险、目标环境和数据影响范围。
4. 本地 case 使用安全占位数据时，ID 默认用 `0` 或明显无效的测试占位值。
5. 用例名、标签或描述中必须标记 `占位ID` / `safe-placeholder`，并说明执行前需要替换为隔离测试环境数据。

批量接口不要把多个互斥或高风险动作塞进同一个请求里，应按业务动作拆成独立用例。例如 `POST /api/v2/admin/batch-auto-discount`：

- `update_coupons.enabled=true` 单独生成“批量启用”用例
- `update_coupons.enabled=false` 单独生成“批量禁用”用例
- `delete_coupons` 单独生成“批量删除”用例，并降低优先级或增加 delete 标签
- 结合服务层或 FormRequest/Validator 补充校验失败用例，例如缺少 `ids`

生成依据不能只看 Eolink 文档字段。Laravel 项目应同时参考：

- 路由映射到的 controller 方法
- FormRequest 或 `Validator::make(...)` 规则
- `$request->get()` / `$request->post()` / `$request->input()` / `$request->put()` 等读取字段
- controller 调用的 service/query 方法
- service 中二次校验、默认注入字段、过滤条件和返回结构

用例断言应先保持保守：平台用例默认只加 HTTP 状态码断言；涉及占位 ID 的业务结果不要强行断言真实数据变化。需要真实结果断言时，先准备隔离测试数据。

### 执行测试

```bash
python scripts/eolink_test_runner.py test-run --api-id 56427399
python scripts/eolink_test_runner.py test-run --case-id 4103063
python scripts/eolink_test_runner.py test-run --case-file api-tests/eolink/cases
```

输出：

```text
api-tests/eolink/reports/eolink-run-YYYYMMDD-HHMMSS.json
```

### 创建或同步接口

根据生成的接口文档创建接口：

```bash
python scripts/eolink_test_runner.py api-create \
  --project-dir /path/to/laravel \
  --path-match /api/admin/users/{id} \
  --method PUT
```

根据生成的接口文档同步接口：

```bash
python scripts/eolink_test_runner.py api-sync \
  --project-dir /path/to/laravel \
  --path-match /api/admin/users/{id} \
  --method PUT
```

根据已有文档 JSON 同步接口：

```bash
python scripts/eolink_test_runner.py api-sync \
  --project-dir /path/to/laravel \
  --doc-file api-tests/eolink/reports/laravel-api-docs-YYYYMMDD-HHMMSS.json
```

输出：

```text
api-tests/eolink/reports/eolink-api-create-YYYYMMDD-HHMMSS.json
api-tests/eolink/reports/eolink-api-sync-YYYYMMDD-HHMMSS.json
```

对应字段说明统一参考：

- [create-or-update-http-api.md](./create-or-update-http-api.md)

## OpenAPI 基础依赖

创建或编辑接口前，通常需要先拿到这 3 个 ID：

1. `space_id`
2. `project_id`
3. `group_id`

推荐获取顺序：

```text
POST /v2/workspace/workspace/search
POST /v2/api_studio/management/project/search
POST /v2/api_studio/management/api/get_group_list
```

如果没有目标分组，可先调用：

```text
POST /v2/api_studio/management/api/add_group
```

完整路径参考：

- [eolink-api-paths.md](./eolink-api-paths.md)

## 配置要求

Eolink 配置读取顺序：

1. 显式 `--config <path>`。
2. 当前项目中的 `api-tests/eolink/api_test_config.json`。
3. 当前项目中的 `api-tests/api_test_config.json`，兼容旧路径。
4. 当前项目根目录中的 `api_test_config.json`，兼容旧路径。
5. 当前 Skill 目录中的 `api_test_config.json`。

配置结构：

```json
{
  "eolink": {
    "space_url": "https://apis.eolink.com",
    "secret_key": "replace-with-eolink-open-api-key",
    "space_id": "replace-with-space-id",
    "project_id": "replace-with-project-id",
    "automated_project_id": "replace-with-automated-test-project-id-if-needed",
    "default_group_id": "replace-with-group-id-if-needed",
    "api_base_path": "/api"
  },
  "targets": {
    "openapi": {
      "base_url": "https://openapi.example.com"
    },
    "admin": {
      "base_url": "https://admin-api.example.com"
    },
    "frontend": {
      "base_url": "https://store-api.example.com"
    }
  }
}
```

## 推荐流程

推荐按下面顺序使用：

1. `init`：初始化项目级配置
2. `group-list` / `group-create`：准备目标接口分组；`case-group-create`：按需准备用例分组
3. `test-gen`：根据 Laravel 文档草稿生成本地 case
4. `api-create` / `api-sync`：创建或同步 Eolink 接口文档
5. `list-cases` / `test-run`：读取并执行平台或本地测试用例
