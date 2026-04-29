# eolink-api-test Skill 使用说明

`eolink-api-test` 用于把 Laravel 接口整理成 Eolink 接口文档，并按接口逻辑生成 Eolink 测试用例。使用时直接在对话中以 `$eolink-api-test` 开头说明目标接口、请求方法和业务含义即可，不需要手动提供脚本参数。

## 适用场景

- 创建或同步 Eolink 接口文档
- 根据 Laravel 路由、Controller、Request、Service、Query 逻辑补全接口入参
- 为已有 Eolink API 生成测试用例
- 对高风险接口生成安全占位用例，但不主动执行

GraphQL 接口不使用本 Skill，应使用 `graphql-api-test`。

## 典型任务指令

使用时建议明确接口路径、HTTP 方法和业务用途。Skill 会根据这些信息定位 Laravel 路由与实现代码，并完成 Eolink 文档或测试用例生成。

| 任务类型 | 指令示例 | 执行目标 |
| --- | --- | --- |
| 创建列表接口文档 | `$eolink-api-test 创建 GET /api/v2/admin/auto-coupons 自动折扣列表接口` | 生成自动折扣列表接口文档，解析查询参数、分页参数和 Query 过滤逻辑 |
| 创建新增接口文档 | `$eolink-api-test 创建 POST /api/v2/admin/auto-coupons 创建自动折扣接口` | 生成创建自动折扣接口文档，解析 FormRequest、Validator 和实际 request 取值 |
| 创建详情接口文档 | `$eolink-api-test 创建 GET /api/v2/admin/auto-coupons/{id} 自动折扣详情接口` | 生成详情接口文档，补充 path 参数和返回结构 |
| 创建编辑接口文档 | `$eolink-api-test 创建 PUT /api/v2/admin/auto-coupons/{id} 编辑自动折扣接口` | 生成编辑接口文档，解析 path 参数、body 参数和更新逻辑 |
| 创建批量操作接口文档 | `$eolink-api-test 创建 POST /api/v2/admin/batch-auto-discount 批量操作自动折扣接口` | 生成批量启用、禁用、删除自动折扣的接口文档 |
| 生成接口测试用例 | `$eolink-api-test 为 Eolink API 56498889 生成测试用例` | 根据已有接口文档和代码逻辑生成测试用例，并同步到 Eolink 平台 |
| 创建用例分组 | `$eolink-api-test 创建 营销模块 的用例分组` | 在自动化测试项目中创建一级用例分组 |
| 创建子用例分组 | `$eolink-api-test 在 营销模块 用例分组中增加 自动折扣 的子用例分组` | 在指定父用例分组下创建子分组 |
| 添加场景用例基本信息 | `$eolink-api-test 在 自动折扣 用例分组下加 创建自动折扣 的场景用例` | 创建自动化测试场景用例基本信息 |
| 编辑场景用例基本信息 | `$eolink-api-test 编辑 创建自动折扣 场景用例基本信息，分组为 自动折扣，优先级 P0` | 更新已有自动化测试场景用例的名称、分组、优先级或描述 |
| 从 API 文档添加步骤 | `$eolink-api-test 在 创建自动折扣 场景用例下，从 API 文档添加 创建自动折扣 API 请求步骤` | 把 API 文档接口作为场景用例步骤加入 |
| 添加步骤并编辑参数 | `$eolink-api-test 在 创建自动折扣 场景用例下，从 API 文档添加 创建自动折扣 API 请求步骤；参数设置为 adjustment_type=flat，指定商品，满件优惠` | 先添加 API 请求步骤，再读取单步骤完整参数并只修改指定请求体字段 |
 
指令中如果未显式提供 HTTP 方法，Skill 会优先根据 Laravel 路由匹配；存在多个匹配方法时，需要补充 method 以避免误判。

## 执行逻辑

收到指令后，Skill 会先根据接口 path 和 method 找到 Laravel route，再定位到对应的 Controller 方法。

如果接口有 FormRequest，例如 `AutoDiscountRuleRequest`，会优先读取里面的验证规则作为入参来源。如果字段没有写在 FormRequest 中，会继续从 Controller 或 Service 里的 `request->get()`、`request->post()`、`request->input()`、`request->put()` 等取值逻辑补充。

如果接口是列表查询，会继续分析 Query 类，例如 `DiscountRuleQuery`，补全可传入的筛选、排序、分页等字段。发现 `page_size` 时，需要同步补充 `page`。

如果接口调用了 Service，会结合 Service 中的二次校验、默认注入字段、过滤条件和返回结构整理文档，避免只按表面参数生成。

## 自动折扣接口示例

### 自动折扣列表

指令：

```text
$eolink-api-test 创建 GET /api/v2/admin/auto-coupons 自动折扣列表接口
```

预期解析：

```text
GET /api/v2/admin/auto-coupons
-> DiscountController@index()
-> 继续解析 DiscountRuleQuery 等查询逻辑
```

输出重点：

- 自动折扣列表接口文档
- query 参数
- 分页参数，例如 `page`、`page_size`
- 筛选、排序等可传字段

### 创建自动折扣

指令：

```text
$eolink-api-test 创建 POST /api/v2/admin/auto-coupons 创建自动折扣接口
```

预期解析：

```text
POST /api/v2/admin/auto-coupons
-> DiscountController@store()
-> AutoDiscountRuleRequest
-> Controller / Service 中补充 request 取值
```

输出重点：

- 创建自动折扣接口文档
- body 参数
- FormRequest 校验规则
- 未写入 FormRequest 但实际读取的字段

### 自动折扣详情

指令：

```text
$eolink-api-test 创建 GET /api/v2/admin/auto-coupons/{id} 自动折扣详情接口
```

预期解析：

```text
GET /api/v2/admin/auto-coupons/{id}
-> DiscountController@show()
```

输出重点：

- `{id}` path 参数
- 自动折扣详情接口说明
- 返回结构示例

### 编辑自动折扣

指令：

```text
$eolink-api-test 创建 PUT /api/v2/admin/auto-coupons/{id} 编辑自动折扣接口
```

预期解析：

```text
PUT /api/v2/admin/auto-coupons/{id}
-> DiscountController@update()
-> FormRequest / request 取值 / Service 逻辑
```

输出重点：

- `{id}` path 参数
- 编辑自动折扣 body 参数
- 校验规则和实际可传字段

### 批量操作自动折扣

指令：

```text
$eolink-api-test 创建 POST /api/v2/admin/batch-auto-discount 批量操作自动折扣接口
```

预期解析：

```text
POST /api/v2/admin/batch-auto-discount
-> DiscountController@batchDiscount()
-> DiscountRuleService::batchDiscount()
```

输出重点：

- `update_coupons`：批量启用或禁用自动折扣
- `update_coupons.ids`：要修改的自动折扣 ID
- `update_coupons.enabled`：目标启用状态
- `delete_coupons`：批量删除自动折扣
- `delete_coupons.ids`：要删除的自动折扣 ID
- 服务端自动注入或限制的字段，例如自动折扣类型

## 生成测试用例

指令：

```text
$eolink-api-test 为 Eolink API 56498889 生成测试用例
```

执行时会先查询该 API 现有用例，避免重复创建；再根据接口文档和代码逻辑生成本地 case，并同步到 Eolink 平台。

批量接口会按业务动作拆分用例，不把多个动作混在一个请求中。例如批量自动折扣接口会拆成：

```text
批量启用自动折扣-占位ID
批量禁用自动折扣-占位ID
批量删除自动折扣-占位ID
批量修改自动折扣状态-缺少ids校验
```

涉及启用、禁用、删除这类会影响业务数据的用例，默认使用占位 ID，例如 `0`，并在用例名、标签或描述中标记 `占位ID` / `safe-placeholder`。默认只生成和新增用例，不主动执行测试。

## 自动化测试场景用例编排

以下命令用于 Eolink 自动化测试项目中的“场景用例”，不是接口文档项目里的“API 测试用例”。自动化测试项目 ID 与接口文档项目 ID 不一定相同。

本项目已验证的 ID 示例：

```text
自动化测试项目 ID: eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4
接口文档项目 ID: Up9smF8c6dfa66b4b4ce0934908cd89edd27b3352f93da4
营销模块用例分组 ID: 364473
自动折扣用例分组 ID: 364475
创建自动折扣场景用例 ID: 1118217
创建自动折扣 API 文档 ID: 56498835
```

### 创建用例分组

对话指令：

```text
$eolink-api-test 创建 营销模块 的用例分组
```

创建一级用例分组：

```bash
python scripts/eolink_test_runner.py case-group-create \
  --group-name 营销模块 \
  --automated-project-id eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4
```

执行要点：

- 先确认当前操作目标是一级分组还是子分组。
- 一级分组只需要 `--group-name`，子分组还要补 `--parent-id`。
- `--automated-project-id` 必须指向自动化测试项目，不是 API 文档项目。

创建子用例分组：

对话指令：

```text
$eolink-api-test 在 营销模块 用例分组中增加 自动折扣 的子用例分组
```

```bash
python scripts/eolink_test_runner.py case-group-create \
  --group-name 自动折扣 \
  --parent-id 364473 \
  --automated-project-id eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4
```

关键规则：

- 用例分组接口属于自动化测试项目，`project_id` 必须是自动化测试项目 ID。
- `group_name` 通过 query 参数提交，不放 JSON body。
- 响应 JSON `status == "success"` 才算成功。

详细契约见 `references/add-case-group.md`。

### 添加场景用例基本信息

对话指令：

```text
$eolink-api-test 在 自动折扣 用例分组下加 创建自动折扣 的场景用例
```

在“自动折扣”用例分组下创建“创建自动折扣”场景用例：

```bash
python scripts/eolink_test_runner.py scene-case-add \
  --group-id 364475 \
  --name 创建自动折扣 \
  --priority 0 \
  --automated-project-id eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4
```

最小成功 JSON 结构：

```json
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "data": {
    "group_id": 364475,
    "case_name": "创建自动折扣",
    "priority": 0
  }
}
```

关键规则：

- 场景用例基本信息必须放在 `data` 对象下。
- `priority` 必须是整数，默认用 `0`；不要传 `P0`。
- 响应 JSON `status == "success"` 才算成功。
- 该命令只创建场景用例基本信息，不添加 API 请求步骤。

详细契约见 `references/add-scene-case.md`。

执行要点：

- 先确定分组 ID，再创建场景用例。
- 只补基本信息，不要顺手添加步骤。
- `priority` 一律传整数，默认 `0`。
- 如果只是在现有用例上补字段，直接走“编辑场景用例基本信息”。

### 编辑场景用例基本信息

对话指令：

```text
$eolink-api-test 编辑 创建自动折扣 场景用例基本信息，分组为 自动折扣，优先级 P0
```

编辑“创建自动折扣”场景用例的基本信息：

```bash
python scripts/eolink_test_runner.py scene-case-edit \
  --case-id 1118217 \
  --group-id 364475 \
  --name 创建自动折扣 \
  --priority 0 \
  --description 创建自动折扣接口场景用例 \
  --automated-project-id eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4
```

最小成功 JSON 结构：

```json
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "data": {
    "case_id": 1118217,
    "group_id": 364475,
    "case_name": "创建自动折扣",
    "priority": 0,
    "case_desc": "创建自动折扣接口场景用例"
  }
}
```

关键规则：

- 编辑接口使用 `PUT /v2/api_studio/automated_test/test_case/edit`。
- `project_id` 是自动化测试项目 ID。
- `case_id`、`group_id`、`case_name`、`priority` 必须放在 `data` 对象下。
- `priority` 必须是整数，默认用 `0`；不要传 `P0`。
- 响应 JSON `status == "success"` 才算成功。
- 该命令只编辑场景用例基本信息，不编辑 API 请求步骤。

详细契约见 `references/edit-scene-case.md`。

执行要点：

- 先确认要编辑的是哪个场景用例，优先用 `case_id` 定位。
- 修改名称、分组、优先级、描述时，只走这一条命令。
- 不要把“编辑基本信息”和“添加步骤”混成一次动作。
- 如果只改名称，保留 `group_id` 和 `priority` 不变即可。

### 添加用例测试步骤：从 API 文档添加 API 请求

对话指令：

```text
$eolink-api-test 在 创建自动折扣 场景用例下，使用 从API文档添加API请求 的方式添加 创建自动折扣 接口步骤
```

把“创建自动折扣”API 文档作为请求步骤添加到“创建自动折扣”场景用例：

```bash
python scripts/eolink_test_runner.py scene-step-add-by-api-doc \
  --case-id 1118217 \
  --api-id 56498835 \
  --api-project-id Up9smF8c6dfa66b4b4ce0934908cd89edd27b3352f93da4 \
  --automated-project-id eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4
```

如果配置中已写入 `eolink.project_id` 和 `eolink.automated_project_id`，可以简化为：

```bash
python scripts/eolink_test_runner.py scene-step-add-by-api-doc \
  --case-id 1118217 \
  --api-id 56498835
```

最小成功 JSON 结构：

```json
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "case_id": 1118217,
  "api_id": [56498835],
  "api_project_id": "Up9smF8c6dfa66b4b4ce0934908cd89edd27b3352f93da4"
}
```

关键规则：

- 请求步骤字段放在根 body，不放 `data` 对象。
- `project_id` 是自动化测试项目 ID。
- `api_project_id` 是接口文档项目 ID。
- `api_id` 必须是数组，脚本会把单个 `--api-id` 自动转成 `[api_id]`。
- 响应 JSON `status == "success"` 才算成功。

已验证结果：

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

详细契约见 `references/add-scene-step-by-api-doc.md`。

执行要点：

- 先保证场景用例已经存在，再补请求步骤。
- 这一步只负责把 API 文档挂到场景用例里，不改场景基本信息。
- `case_id` 用场景用例 ID，`api_id` 用接口文档 ID。
- 如果同一场景要加多步，逐步补，不要一次混多个接口。

### 添加 API 请求步骤后编辑请求参数

对话指令：

```text
$eolink-api-test 在 创建自动折扣 场景用例下，使用 从API文档添加API请求 的方式添加 创建自动折扣 接口步骤；参数需要做成 adjustment_type=flat 固定金额；指定商品，随机生成几个 id；adjustment_level_type=quantity 使用满件
```

执行流程：

```text
1. scene-step-add-by-api-doc 添加 API 文档请求步骤
2. GET /v2/api_studio/automated_test/test_case/get 查询场景用例步骤列表，找到新增步骤 conn_id
3. GET /v2/api_studio/automated_test/single_case/get 获取该步骤完整 single_case_info
4. 以 single_case_info 作为 edit 请求的 data 原始值，只修改用户指定参数
5. PUT /v2/api_studio/automated_test/single_case/edit 保存
6. 再次 GET /v2/api_studio/automated_test/single_case/get 验证参数已保存
```

第一步命令：

```bash
python scripts/eolink_test_runner.py scene-step-add-by-api-doc \
  --case-id 1118217 \
  --api-id 56498835 \
  --api-project-id Up9smF8c6dfa66b4b4ce0934908cd89edd27b3352f93da4 \
  --automated-project-id eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4
```

获取新增步骤 `conn_id`：

```text
GET /v2/api_studio/automated_test/test_case/get
```

查询参数：

```json
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "case_id": 1118217
}
```

获取单个步骤完整参数：

```text
GET /v2/api_studio/automated_test/single_case/get
```

查询参数：

```json
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "case_id": 1118217,
  "conn_id": 2550381
}
```

参数编辑规则：

- `single_case/get` 返回的 `single_case_info` 放到 `single_case/edit` 请求体的 `data` 字段。
- 只修改用户指定字段，其他字段原样保留。
- 不要根据 `test_case/get` 返回的 `single_case_list` 摘要字段拼编辑 payload。
- `filter_operator=product` 这类口语指令要按实际参数树落到 `filters.filter_type=product`；`filters.operator` 是包含/排除操作符，指定商品时通常保持 `in`。
- 如果 `case_data.auth` 从查询接口返回 `[]`，编辑时按接口结构补为 `{"status": 0}`。
- 如果 `case_data.message_encoding` 为空，编辑时补为 `utf-8`。

创建自动折扣固定金额、指定商品、满件场景的实际参数落点：

```text
adjustment_type = flat
filters.filter_type = product
filters.operator = in
filters.object_ids = [730184, 730527, 731092]
adjustments.adjustment_level_type = quantity
```

保存接口：

```text
PUT /v2/api_studio/automated_test/single_case/edit
```

请求体结构：

```text
{
  "space_id": "space-o74jhl",
  "project_id": "eYuPZVjc6dfa66b4b4ce0934908cd89edd27b3352f93da4",
  "module": 0,
  "data": <single_case/get 返回的 single_case_info，且只修改目标字段>
}
```

成功响应：

```json
{
  "type": "single_case",
  "status": "success",
  "connID": 2550381
}
```

详细契约见 `references/edit-scene-case.md`。

### 建议执行顺序

```text
1. case-group-create 创建一级用例分组
2. case-group-create --parent-id 创建子用例分组
3. scene-case-add 创建场景用例基本信息
4. scene-case-edit 按需编辑场景用例基本信息
5. scene-step-add-by-api-doc 从 API 文档添加 API 请求步骤
6. 查询 /v2/api_studio/automated_test/test_case/get 确认 single_case_list 并拿 conn_id
7. 如需改步骤参数，查询 /v2/api_studio/automated_test/single_case/get 获取完整 single_case_info
8. 调用 /v2/api_studio/automated_test/single_case/edit 只修改目标字段并保存
9. 再次查询 /v2/api_studio/automated_test/single_case/get 验证
```

执行导向：

- 先建结构，再补内容。
- 先分组，再场景，再步骤。
- 先用 `case_id` 和 `group_id` 定位，再执行编辑。
- 编辑步骤参数时，先用 `conn_id` 定位，再用 `single_case/get` 获取完整参数。
- 需要更快执行时，优先把指令写完整，而不是拆成多轮模糊确认。

## 生成原则

- 不能只根据用户给出的 path 和中文名称生成。
- 必须根据 path 和 method 找 route。
- 必须定位 Controller 的对应方法。
- 必须结合 FormRequest、Validator、request 取值补全参数。
- 列表接口必须继续解析 Query 类，补充筛选、排序、分页参数。
- 写接口必须结合 Service 逻辑，补充实际可传字段和返回结构。
- 批量接口必须按业务动作拆分测试用例。
- 高风险接口默认不执行测试，只生成文档或用例。
