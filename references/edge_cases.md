# TypeForge 边界情况与故障排除

## 常见边界情况

### 1. 空值处理

| 场景 | 行为 | 建议 |
|------|------|------|
| 所有值均为 null | 推断为 `unknown` + 警告 | 手动标注类型 |
| 部分值为 null | 标记字段 `可选` + `null` | 确认业务逻辑 |
| undefined（JSON 中无此字段） | 不在类型中出现 | 如需要，手动添加为可选 |
| 嵌套对象中某层为 null | 该嵌套类型标记为 ` | null` | |

### 2. 类型冲突

| 场景 | 行为 |
|------|------|
| 同字段有时 string 有时 number | 生成 `string | number` |
| 同字段有时 object 有时 null | 生成 `ObjType | null` |
| 同字段有时 string[] 有时 number[] | 生成 `(string | number)[]` |
| 同字段有时 object 有时 array | 生成 `ObjType | ArrayType[]`（警告） |

### 3. 大型 JSON 处理

| 数据量 | 行为 |
|--------|------|
| < 100 个样本 | 全量分析 |
| 100-500 个样本 | 采样前 100 个，其余仅统计字段出现率 |
| > 500 个样本 | 采样前 100 个，标注 `// 样本截断` |
| > 1000 行 JSON | 提取顶层结构，深层采样子集 |

### 4. 非标准字段名

| 字段名 | 行为 |
|--------|------|
| `class` | 输出 `"class"` (带引号)，警告 reserved word |
| `delete` | 输出 `"delete"` (带引号) |
| `123field` | 输出 `"123field"` (带引号) |
| `field-name` | 输出 `"field-name"` (带引号) |
| `$special` | 保留，输出 `$special` |

### 5. 循环引用检测

虽然 JSON 不支持循环引用，但某些 API 设计会模拟自引用：

```json
{
  "id": 1,
  "parent": { "id": 2, "parent": null }
}
```

在此场景中，`parent` 字段会被推断为自引用类型 `ParentType | null`。

检测到自引用时：
- 添加注释 `// 自引用结构`
- 在 Zod 输出中不使用 `.object()` 而使用 `z.lazy()`

## 故障排除

### 问题：生成的类型太宽泛（所有字段都是 string）

**原因**：输入数据中字段值格式单一，TypeForge 按样本值推断。

**解决**：
1. 提供多个不同状态的样本数据
2. 在 JSON 中确保数值字段是数字类型而非字符串 `"42"` → `42`
3. 使用 `--strict` 模式

### 问题：嵌套类型命名冲突

**原因**：不同路径的同名字段共用类型名。

**解决**：TypeForge 自动加父类型前缀。如 `data.user.profile` → `DataUserProfile`。

### 问题：Zod schema 生成不完整

**原因**：某些复杂联合类型无法自动映射到 Zod API。

**解决**：
- 包含 `|` 的非枚举联合类型 → 生成 `z.union([...])`
- 包含函数的字段 → 跳过，标注 `// Cannot map to Zod`
- 自引用 → 生成 `z.lazy(() => TypeSchema)`
