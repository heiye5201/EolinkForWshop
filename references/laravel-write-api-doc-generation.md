# Laravel 写接口文档生成规则

本文档约束 `scripts/laravel_api_doc_generator.py` 和人工补充 Eolink 文档时，对 Laravel POST、PUT、PATCH、DELETE、详情类接口的解析流程。

## 适用场景

当用户要求创建或同步写接口文档，例如：

```text
PUT /api/v2/admin/auto-coupons/{id}
```

必须按 method + path 精确定位路由，不能只按 path 判断。相同 path 的不同 method 必须生成不同 Eolink 接口，例如：

```text
GET  /api/v2/admin/auto-coupons/{id}  自动折扣详情
PUT  /api/v2/admin/auto-coupons/{id}  编辑自动折扣
```

## 路由与 Controller 定位

生成器必须先从 Laravel 路由定位到 controller 方法：

```php
$api->put('auto-coupons/{id}', 'Discount\DiscountController@update');
```

对应：

```text
App\Http\Controllers\Admin\API\Discount\DiscountController@update
```

然后读取：

- 方法签名
- 路径参数
- FormRequest 类型
- Service 调用
- Service 中实际读取、保存、格式化的字段

## 路径参数

如果路由包含 `{id}`，必须生成路径参数：

```json
{
  "param_key": "id",
  "param_from": "path"
}
```

对于编辑接口，`id` 必须标记为必填，说明为“用于定位要编辑的数据，找不到时返回 404”。

## FormRequest 规则

写接口优先解析 controller 方法参数中的 FormRequest：

```php
public function update($id, AutoDiscountRuleRequest $request, DiscountRuleService $discountService)
```

必须解析：

- 当前 FormRequest 的 `rules()`
- 父类 `parent::rules()`
- trait 中被 rules 间接调用的方法
- `prepareForValidation()` / `merge()` 自动注入字段

如果 FormRequest 动态合并规则，不能只解析当前类直接返回的数组。

示例：

```php
class AutoDiscountRuleRequest extends DiscountRuleRequest
{
    protected function prepareForValidation()
    {
        $this->merge([
            'is_code' => false,
            'real_bulk_discount' => 0,
        ]);
    }

    public function rules()
    {
        $rules = parent::rules();
        $rules['real_bulk_discount'] = ['required', Rule::in([0, 1])];
        return $rules;
    }
}
```

文档必须说明：

- `is_code=false` 为服务端自动注入，客户端通常无需传
- `real_bulk_discount=0` 为服务端自动注入，客户端通常无需传

## Service 实际字段补充

如果某字段没有显式验证规则，但在 Service 中实际读取或保存，也必须补充到文档。

常见来源：

```php
$request->input('field')
$request->get('field')
$request->post('field')
$request->put('field')
$request['field']
$request->all()
collect($data)->only([...])
```

例如 `DiscountRuleService::formatDiscountRule()` 保存：

```php
collect($discountData)->only([
    'enabled', 'code', 'combining', 'is_code', 'title', 'description',
    'starts_at', 'ends_at', 'allocation_method', 'discount_class',
    'discount_type', 'filters', 'usage_limit_per_user', 'usage_limit',
    'exclusive', 'conditions', 'preference_type', 'adjustments',
    'adjustment_type', 'real_bulk_discount', 'max_discount_sum',
    'no_expiration', 'show_message'
])
```

如果 `max_discount_sum` 等字段没有被显式验证，但会被保存，应在参数说明中标注：

```text
未在验证规则中显式校验，但 Service 会保存该字段。
```

## POST 与 PUT 的复用规则

如果 POST 创建接口与 PUT 编辑接口使用同一个 FormRequest，例如：

```php
store(AutoDiscountRuleRequest $request, ...)
update($id, AutoDiscountRuleRequest $request, ...)
```

PUT 编辑接口应复用 POST 创建接口的请求体字段，并额外补充路径参数：

```text
id
```

说明必须区分：

- POST：创建资源
- PUT：按路径参数 `id` 更新已有资源

## 服务端筛选条件

如果更新或详情接口调用 Service 时传入类型参数：

```php
$discountService->updateDiscount($request, $id, 'auto_discount');
```

必须追踪 Service 内部筛选逻辑，并写入接口说明。

示例：

```php
filterDiscountType($query, 'auto_discount')
```

表示服务端限定：

```text
real_bulk_discount=0
is_code=0
discount_type=bulk_discount
```

这些是服务端筛选条件，不作为客户端必传字段。

## 响应结构

写接口响应优先从 Service 返回值推断。

如果 Service 返回 Eloquent model，例如：

```php
$info->makeHidden(['show_message']);
return $info;
```

文档应生成“更新后的资源对象”示例，并在说明中标注隐藏字段。

## Eolink 创建规则

创建或同步 Eolink 接口时，必须按 method + path 区分接口：

```text
POST /api/v2/admin/auto-coupons
GET  /api/v2/admin/auto-coupons/{id}
PUT  /api/v2/admin/auto-coupons/{id}
```

不要因为 path 相同就覆盖其他 method 的文档。

PUT/POST JSON 请求体通常使用：

```json
{
  "api_request_param_type": "json",
  "api_request_param_json_type": "object"
}
```

路径参数、query 参数、body 参数都统一进入 `api_request_param`，但必须正确设置：

```json
{
  "param_from": "path|query|body"
}
```

## 当前项目示例：编辑自动折扣

接口：

```text
PUT /api/v2/admin/auto-coupons/{id}
```

Controller：

```text
App\Http\Controllers\Admin\API\Discount\DiscountController@update
```

规则来源：

```text
App\Http\Requests\Discount\Admin\AutoDiscountRuleRequest
App\Http\Requests\Discount\DiscountRuleRequest
App\Http\Requests\Discount\DiscountRequestTrait
App\Services\Discount\DiscountRuleService::updateDiscount
```

必须生成：

- 路径参数 `id`
- 与创建自动折扣一致的请求体字段
- `is_code=false`、`real_bulk_discount=0` 服务端自动注入说明
- `type=auto_discount` 对应的服务端筛选条件说明
- 更新成功后返回自动折扣对象示例
