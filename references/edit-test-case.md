# test_case_edit

接口：

```text
POST /v2/api_studio/management/test_case/edit
```

## 说明

这个接口的 Body 结构与 [add-test-case.md](./add-test-case.md) 基本一致。

可以直接复用：

- 字段理解
- `case_data` 结构
- `advanced_setting` 结构
- 各类 `*_verification` 结构
- body 类型说明
- 实践约定

## 唯一核心差异

编辑接口与新增接口相比，需要特别按下面方式理解：

| 参数名 | 类型 | 必填 | 说明 |
|------|------|------|------|
| case_id | [int] | `是` | 测试用例ID |

并且这里不再强调 `api_id` 作为必填 body 字段；编辑时以 `case_id` 作为核心定位字段。

## 编辑场景最小理解

也就是说，编辑接口可以理解成：

- 直接沿用 [add-test-case.md](./add-test-case.md) 的整套 Body 结构
- 在最外层额外补 `case_id`
- 不需要再按新增接口那样强调传 `api_id`
- 通过 `case_id` 指向已存在的测试用例并执行更新

## 最小示例

```json
{
  "space_id": "space-o74jhl",
  "project_id": 123456,
  "case_id": 4103063,
  "case_name": "正常编辑场景",
  "case_data": {},
  "advanced_setting": {},
  "status_code_verification": {},
  "response_result_verification": {},
  "response_time_verification": {},
  "response_header_verification": {}
}
```

## 实践约定

- 编辑前先调 `get_info`
- 以已有 case 的完整结构为基础修改
- 不建议只凭猜测拼接局部字段
- 典型流程：
  `get_list` -> `get_info` -> 基于原 case 补 `case_id` 后提交 `edit`
