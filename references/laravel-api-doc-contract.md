# Laravel API 文档草稿契约

本文档约束 `scripts/laravel_api_doc_generator.py` 的输入方式、输出结构和使用边界。

这份文档关注“如何从 Laravel 项目生成接口文档草稿”。
如果后续要把草稿同步到 Eolink，字段定义以这些 reference 为准：

- [create-or-update-http-api.md](./create-or-update-http-api.md)
- [eolink-api-paths.md](./eolink-api-paths.md)

## 用途

新增能力：根据 Laravel 路由和代码结构生成接口文档草稿。

默认要求：输出给 Eolink 的内容统一使用中文。

脚本：

```bash
python scripts/laravel_api_doc_generator.py
```

## 输入方式

支持 4 种方式，至少提供一种：

### 1. 直接传路由行

```bash
python scripts/laravel_api_doc_generator.py \
  --project-dir /path/to/laravel \
  --route "PUT api/admin/users/{id} App\\Http\\Controllers\\Admin\\UserController@update"
```

### 2. 从文本文件读取多行路由

```bash
python scripts/laravel_api_doc_generator.py \
  --project-dir /path/to/laravel \
  --routes-file api-tests/eolink/routes.txt
```

### 3. 使用 `php artisan route:list --json` 导出的 JSON

```bash
php artisan route:list --json > api-tests/eolink/routes.json
python scripts/laravel_api_doc_generator.py \
  --project-dir /path/to/laravel \
  --route-list-json api-tests/eolink/routes.json \
  --path-match /api/admin/users
```

### 4. 在 Laravel 项目内直接调用 artisan

```bash
python /path/to/ApiAutoTest/skills/eolink-api-test/scripts/laravel_api_doc_generator.py \
  --project-dir /path/to/laravel \
  --use-artisan \
  --path-match /api/admin/users \
  --method PUT
```

如果你只有“路由地址”，推荐直接这样用：

```bash
python /path/to/ApiAutoTest/skills/eolink-api-test/scripts/laravel_api_doc_generator.py \
  --project-dir /path/to/laravel \
  --path-match /api/admin/users/{id} \
  --method PUT \
  --fetch-response
```

## 输出

默认输出：

```text
api-tests/eolink/reports/laravel-api-docs-YYYYMMDD-HHMMSS.json
```

输出结构主要包含：

- 路由方法、路径、控制器
- 请求字段定义
- 返回体定义
- 中文说明与 warning

当前草稿的目标不是直接等价于 Eolink OpenAPI body，而是为后续 `api-create` / `api-sync` 提供稳定输入。

## 草稿内容来源

脚本会综合以下信息生成草稿：

- `FormRequest`
- 控制器中的 `$request->validate([...])`
- action 中实际通过 `$request->input()` / `get()` / `post()` / `only()` 使用到的字段
- controller 方法签名中的 `*Query` / `*QueryBuilder`，包括 `allowedFilters`、`allowedSorts`、`allowedAppends`、`defaultSort`
- Laravel 分页调用，例如 `paginate($request->input('page_size', 25))`，需要同时生成 `page` 与 `page_size`
- 开启 `--fetch-response` 后的真实接口响应
- 控制器中可静态解析的返回体

QueryBuilder 和分页解析的详细规则见：

```text
references/laravel-query-builder-doc-generation.md
```

POST、PUT、PATCH、DELETE、详情类接口的解析规则见：

```text
references/laravel-write-api-doc-generation.md
```

## 生成约束

- 优先解析控制器方法参数中的 `FormRequest`
- `FormRequest` 不只看当前类；如果 `rules()` 调用 `parent::rules()`、trait 方法或 helper 方法，必须继续追踪父类、trait、同类方法返回的规则，尽量合并出最终入参集合
- 如果没有 `FormRequest`，回退解析 `$request->validate([...])`
- 请求体优先取“验证规则”和“action 中实际使用字段”的并集；如果某字段没有验证规则，但在 controller / service / request 对象中通过 `$request->input()`、`$request->get()`、`$request->post()`、`$request->put()`、`$request[...]`、`$request->all()` 后的格式化/保存逻辑中实际读取或保存，也要补充进文档，并在说明里标注“未显式验证但实际使用/保存”
- 对于 `prepareForValidation()` / `merge()` 自动注入的字段，需要写入说明；如果客户端通常不需要传，标注“服务端自动合并，客户端通常无需传”
- 返回体优先使用真实请求结果
- 如果真实请求失败，再回退静态分析结果
- 同一路径不同 HTTP method 必须分别生成文档和 Eolink 接口，不能只按 path 覆盖；例如 `GET /resource/{id}` 和 `PUT /resource/{id}` 是两个接口
- 无法可靠推断时，输出中文 `warnings`

## 与项目配置的关系

使用 `--fetch-response` 时，会从项目配置里的 `targets.<name>.base_url` 发起真实请求。

项目配置优先读取：

```text
api-tests/eolink/api_test_config.json
```

项目目标配置按 3 套服务拆分：

- `targets.openapi`
- `targets.admin`
- `targets.frontend`

`--target auto` 时：

- 按 `route_services` 从路由自动判断命中哪个服务

真实请求认证头：

- 按 `route_auth` + `auth_profiles` 自动选择

默认内置 4 种认证类型：

- `openapi`
- `admin`
- `store`
- `public`

## 输出边界

这份输出是“接口文档草稿”，不是最终 Eolink 平台请求体。

也就是说：

- 草稿负责表达 Laravel 代码里能推断出的接口定义
- Eolink 平台入参重组由 `api-create` / `api-sync` 完成
- 真正同步到平台时，字段口径应以 [create-or-update-http-api.md](./create-or-update-http-api.md) 为准

## 同步到 Eolink 前的依赖

如果后续要把文档草稿同步到 Eolink 平台，通常还需要先补齐：

- `space_id`
- `project_id`
- `group_id`

推荐获取顺序：

```text
POST /v2/workspace/workspace/search
POST /v2/api_studio/management/project/search
POST /v2/api_studio/management/api/get_group_list
```

如果没有接口分组，先调用：

```text
POST /v2/api_studio/management/api/add_group
```

拿齐 3 个 ID 后，再调用：

```text
POST /v2/api_studio/management/api/create_or_update_http_api
```

## 局限性

返回体静态分析仍然有局限，以下情况可能无法完整展开：

- 变量中转
- Resource / ResourceCollection
- 服务层封装返回
- 动态拼装数组
- 条件分支下的多态返回

因此，文档草稿应理解为“尽量自动生成的基础稿”，不是绝对完整的最终文档。

## 推荐流程

推荐按下面顺序使用：

1. 生成 Laravel 文档草稿
2. 检查 `warnings`
3. 必要时开启 `--fetch-response` 补强返回体
4. 再把草稿交给 `eolink_test_runner.py api-create` 或 `api-sync`
