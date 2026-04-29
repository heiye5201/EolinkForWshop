# Laravel QueryBuilder 文档生成规则

本文档约束 `scripts/laravel_api_doc_generator.py` 根据 Laravel controller、QueryBuilder 和分页逻辑生成 Eolink 接口文档草稿的规则。

## 适用场景

当用户只给接口地址，例如：

```text
/api/v2/admin/auto-coupons
```

生成器必须先定位 Laravel 路由，再找到对应 controller 方法，例如：

```text
App\Http\Controllers\Admin\API\Discount\DiscountController@index
```

然后继续解析该方法签名、方法体和相关 QueryBuilder。

## Controller 方法解析

生成器必须读取 controller 方法签名和方法体：

- 方法签名中的 `FormRequest` 用于解析请求校验字段。
- 方法签名中的 `*Query` 或 `*QueryBuilder` 用于解析列表查询参数。
- 方法体中的 `$request->input('page_size', 25)`、`paginate(...)` 用于解析分页参数。
- 方法体中的 `select($filters)` 或类似字段列表用于推断分页返回字段。

示例：

```php
public function index(Request $request, DiscountRuleQuery $query)
{
    $filters = ['id', 'enabled', 'title'];
    return new DiscountRuleCollection(
        $query->select($filters)->paginate($request->input('page_size', 25))
    );
}
```

该示例必须生成：

- `page`
- `page_size`
- `DiscountRuleQuery` 中允许的 filter/sort/append 参数
- 分页响应结构 `data`、`links`、`meta`

## QueryBuilder 解析

当 controller 方法签名中出现 QueryBuilder 参数时，必须打开对应类文件，例如：

```php
use App\Http\Queries\DiscountRuleQuery;

public function index(Request $request, DiscountRuleQuery $query)
```

应解析：

- `allowedFilters([...])`
- `allowedSorts([...])`
- `allowedAppends([...])`
- `defaultSort(...)`

### allowedFilters

以下写法都必须转成 query 参数：

```php
AllowedFilter::scope('search')
AllowedFilter::exact('id', 'ID')
'adjustment_type'
```

生成到 Eolink 时使用 `filter[field]` 形式：

```text
filter[search]
filter[id]
filter[adjustment_type]
```

参数说明必须标注来源，例如：

```text
来自 QueryBuilder allowedFilters(scope search)
```

### allowedSorts

`allowedSorts` 必须生成 `sort` 参数。

示例：

```php
->defaultSort('-id')
->allowedSorts([
    AllowedSort::field('created_at', 'created_at'),
    AllowedSort::field('updated_at', 'updated_at'),
])
```

生成：

```text
sort
```

说明中必须包含：

- 默认排序
- 支持字段
- `-` 前缀表示倒序

### allowedAppends

`allowedAppends` 必须生成 `append` 参数。

示例：

```php
->allowedAppends(['active', 'product_count'])
```

生成：

```text
append=active,product_count
```

## 分页参数规则

如果方法体中检测到：

```php
paginate($request->input('page_size', 25))
```

必须同时生成：

- `page`
- `page_size`

原因：Laravel paginator 默认使用 query 参数 `page` 表示页码；`page_size` 只控制每页数量。

`page_size` 示例值和默认值取 controller 中的默认值，例如 `25`。

## 返回结构规则

如果 controller 返回 `ResourceCollection` 或对 query 执行 `paginate(...)`，文档草稿必须生成分页响应示例：

```json
{
  "data": [],
  "links": {
    "first": "https://example.com?page=1",
    "last": "https://example.com?page=1",
    "prev": null,
    "next": null
  },
  "meta": {
    "current_page": 1,
    "from": 1,
    "last_page": 1,
    "per_page": 25,
    "to": 1,
    "total": 1
  }
}
```

`data` 内字段优先来自 controller 中 `select($filters)` 指向的字段数组；如果 QueryBuilder 中存在 `allowedAppends`，可作为追加字段补充进返回示例。

## Eolink 参数落地

生成 Eolink 接口时，上述 query 参数必须最终进入 `api_request_param`。

GET 列表接口通常使用：

```json
{
  "api_request_param_type": "form-data",
  "api_request_param_json_type": "object",
  "api_request_raw": "{}"
}
```

所有查询参数必须设置：

```json
{
  "param_from": "query"
}
```

## 注意事项

- 服务端固定条件，例如 controller 中额外链式调用的 `where(...)`，不应作为客户端必传参数，但应写入接口说明。
- 如果 QueryBuilder 允许某字段但 controller 又固定了冲突条件，应在参数备注中说明不建议传冲突值。
- 文档文案使用中文；JSON 字段名和脚本字段名保持英文。
