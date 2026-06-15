# TypeScript 类型推断规则参考

## 基本类型映射

| JSON 值 | TypeScript 类型 | 备注 |
|---------|----------------|------|
| `"hello"` | `string` | |
| `42` | `number` | 整数和浮点数统一 |
| `3.14` | `number` | |
| `true` / `false` | `boolean` | |
| `null` | `null` | 标记字段可选 |
| `[]` | `unknown[]` | 空数组无法推断元素类型 |
| `{}` | `Record<string, unknown>` | 空对象无法推断值类型 |

## 联合类型推断

当多样本中同一字段出现不同结构：

```json
// 样本 1
{ "result": { "type": "text", "content": "hello" } }
// 样本 2  
{ "result": { "type": "image", "url": "pic.jpg" } }
```

推断为联合类型（带判别字段）：

```ts
type Result = 
  | { type: "text"; content: string }
  | { type: "image"; url: string }
```

## 可选字段标记规则

| 出现情况 | 推断结果 |
|---------|---------|
| 所有样本都出现 | 必填字段 |
| 部分样本出现 | `field?: Type` |
| 出现在部分样本且含 null | `field?: Type | null` |
| 所有样本都不出现 | 不在类型中出现 |

## 命名推断规则

从 JSON 字段名推断 TypeScript 类型名：

| JSON 字段 | 推断类型名 | 规则 |
|-----------|-----------|------|
| `user` | `User` | 首字母大写 |
| `users` | `User[]` | 去复数 + 数组标记 |
| `user_list` | `UserList` | snake_case → PascalCase |
| `created_at` | `CreatedAt` | 下划线转大写 |
| `APIResponse` | `ApiResponse` | 保留原始大小写 |
| `user-profile` | `UserProfile` | 短横线转大写 |

## 特殊字符串格式识别

| 样本值示例 | 识别格式 | 注释 |
|-----------|---------|------|
| `2024-01-15T10:30:00Z` | ISO 8601 | `string // ISO 8601 日期格式` |
| `user@example.com` | Email | `string // 邮箱格式` |
| `https://cdn.example.com/1.jpg` | URL | `string // URL 地址` |
| `550e8400-e29b-41d4-a716-446655440000` | UUID | `string // UUID 格式` |
| `SGVsbG8gd29ybGQ=` | Base64 | `string // Base64 编码` |

## 嵌套深度处理

| 深度 | 行为 |
|------|------|
| 0-3 层 | 正常展开为独立 interface |
| 4-5 层 | 展开但带注释 `// 深层嵌套` |
| 6+ 层 | 截断，标注 `// 嵌套层级过深` |

## 多源输入支持

| 输入格式 | 特殊处理 |
|---------|---------|
| JSON 文件 | 直接解析 |
| JSON 字符串 | 直接解析 |
| YAML 文件 | 自动转 JSON（需 PyYAML 或内置轻量解析器） |
| GraphQL 响应 | 自动提取 `data` 字段，移除 `__typename` |
| HTTP URL | 自动抓取 JSON，处理 `fetch` 和标准响应 |
