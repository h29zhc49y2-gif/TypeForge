---
name: TypeForge
description: >
  从 JSON 数据/API 返回值自动生成 TypeScript 类型定义。
  智能推断字段类型、可选性、联合类型、嵌套结构。
  支持生成 Zod/Yup 校验 schema 和 JSDoc 注释。
  支持 JSON / YAML / GraphQL 响应 / Protobuf 等多种输入格式。
version: 1.0.0
tags: [TypeScript, 类型生成, 接口类型, 代码生成, JSON, API]
triggers:
  - 生成类型定义
  - 生成TypeScript类型
  - JSON转类型
  - 生成interface
  - 生成type
  - 类型推断
  - 生成Zod schema
  - 生成Yup schema
  - API返回类型
  - 接口类型定义
  - typescript type from json
  - json to ts
---

# TypeForge

## 任务目标

从 JSON 数据或 API 返回值中自动推断并生成完整的 TypeScript 类型定义。输出包含 interface/type、联合类型、可选字段标记、JSDoc 注释，可选生成 Zod/Yup 校验 schema。

## 执行流程

### Step 1：解析输入

运行解析脚本，支持多种输入格式：

```bash
python scripts/parse_input.py "<输入>"
```

`<输入>` 可以是：
- **JSON 文件路径**：`data/api-response.json`
- **JSON 字符串**：直接粘贴的 JSON 文本
- **YAML 文件路径**：`data/config.yaml`
- **GraphQL 响应**：`data/graphql-response.json`（自动识别 `data.__typename`）
- **URL**：`https://api.example.com/users`（自动抓取 JSON 响应）

解析输出：结构化的字段列表、嵌套层级、值类型分布。

### Step 2：类型推断

```bash
python scripts/infer_types.py --input "<解析后的JSON>" [选项...]
```

选项：
- `--strict`：严格模式，不推断为 `any`，每个字段都必须有确定类型
- `--zod`：同时生成 Zod 校验 schema
- `--yup`：同时生成 Yup 校验 schema
- `--jsdoc`：生成带中文 JSDoc 注释的版本
- `--root-name <name>`：根类型名称（默认 RootType）
- `--no-nullable`：字段默认不为 null（用 undefined 替代）

### Step 3：输出类型定义

向用户展示生成的 TypeScript 代码，包括：
- 嵌套 interface/type 定义
- 联合类型（`"pending" | "success" | "failed"`）
- 可选字段标记（`field?:`）
- 数组类型（`ItemType[]`）
- 递归引用（自引用结构）
- JSDoc 注释（如果启用）
- Zod/Yup schema（如果启用）

### Step 4：摘要报告

向用户报告：
- 生成了几个 interface/type
- 检测到几组联合类型
- 几个字段标记为可选（出现在部分样本中）
- 无法精确推断的字段（建议人工确认）

---

## 核心推断规则

### 规则 1：基本类型推断（从样本值推断）

| JSON 值 | 推断为 | 示例 |
|---------|--------|------|
| `"hello"` | `string` | |
| `42` | `number` | |
| `3.14` | `number` | |
| `true` / `false` | `boolean` | |
| `null` | `null`（标记为可选） | |
| `[]` | `unknown[]`（警告） | 无法推断元素类型 |
| `{}` | `Record<string, unknown>`（警告） | 无法推断键值类型 |

### 规则 2：联合类型推断（跨样本合并）

当同一字段在不同样本中出现不同类型时，生成联合类型：

```json
// 样本 1: { "status": "pending" }
// 样本 2: { "status": "success" }
// 样本 3: { "status": "failed" }
```
→ 生成：`status: "pending" | "success" | "failed"`

当样本超过 10 个且值不重复时，回退为 `string` 并标注 `// 样本值: "val1", "val2", ...`

### 规则 3：数字字面量检测

```json
// { "code": 200 } 在多个样本中始终为固定值
```
→ 生成：`code: 200`（数字字面量类型）并标注 `// 固定值`

### 规则 4：数组类型推断

```json
// { "users": [{ "id": 1, "name": "Alice" }, { "id": 2, "name": "Bob" }] }
```
- 数组元素为对象 → 提取为独立 interface
- 数组元素为基本类型 → `string[]`, `number[]`
- 数组元素为空 → `unknown[]`（警告）
- 混合类型 → `(string | number)[]`

### 规则 5：可选字段检测

```json
// 样本 1: { "name": "Alice", "avatar": "url" }
// 样本 2: { "name": "Bob" }
```
- `name` 在所有样本中出现 → 必填
- `avatar` 仅在部分样本中出现 → 可选 `avatar?:`
- 字段值为 `null` 且非必现 → `field?: string | null`

### 规则 6：嵌套类型命名

```json
// { "user": { "profile": { "avatar": "url" } } }
```
生成嵌套 interface：
```ts
interface RootType { user: User; }
interface User { profile: Profile; }
interface Profile { avatar: string; }
```

命名规则：从字段名推断类型名（PascalCase），去复数（users → User[]），加前缀避免冲突（ApiUser vs User）。

### 规则 7：JSDoc 注释生成

从字段名智能推断注释：
- `created_at` → `/** 创建时间 */`
- `user_count` → `/** 用户数量 */`
- `is_active` → `/** 是否激活 */`
- `error_msg` → `/** 错误信息 */`

### 规则 8：特殊格式识别

自动识别并标注特殊格式：
- ISO 日期字符串 → `string` + `/** ISO 8601 日期格式 */`
- 邮箱地址 → `string` + `/** 邮箱格式 */`
- URL → `string` + `/** URL 地址 */`
- UUID → `string` + `/** UUID 格式 */`
- Base64 → `string` + `/** Base64 编码 */`

---

## 输出格式示例

### 标准输出（仅 TypeScript）

```ts
// ===== API 用户列表响应 =====

interface User {
  id: number;
  name: string;
  email: string;  // 邮箱格式
  status: "active" | "inactive" | "pending";
  avatar?: string | null;  // URL 地址
  created_at: string;  // ISO 8601 日期格式
  tags: string[];
}

interface ApiResponse {
  code: number;
  message: string;
  data: {
    users: User[];
    total: number;
    page: number;
  };
}
```

### 带 Zod Schema

```ts
import { z } from "zod";

const UserSchema = z.object({
  id: z.number(),
  name: z.string(),
  email: z.string().email(),
  status: z.enum(["active", "inactive", "pending"]),
  avatar: z.string().url().nullable().optional(),
  created_at: z.string().datetime(),
  tags: z.array(z.string()),
});
```

---

## 边界情况处理

1. **空数组 `[]`** → 推断为 `unknown[]`，警告用户添加类型注解
2. **空对象 `{}`** → 推断为 `Record<string, unknown>`
3. **多层嵌套超过 5 层** → 截断到 5 层，第 6 层标注 `// 嵌套层级过深，请人工确认`
4. **字段名含特殊字符** → 保留并加 `@deprecated` 注释
5. **超大 JSON (>5000行)** → 采样前 100 行推断，其余字段标注 `// 样本截断，请确认`
6. **循环引用（JSON 不可能出现，但用户可能提供 TS 类型描述文件）** → 检测并打断循环
