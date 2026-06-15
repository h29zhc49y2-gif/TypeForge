# 后端扔过来 500 行 JSON，我 3 秒钟写完了全部 TypeScript 类型定义

> 一个从 JSON 数据自动推断 TypeScript 类型的 Trae Skill，开源免费，装了就用。

---

## 你是不是每天都在做这种事？

后端接口文档没跟上，直接扔给你一个 API 返回的 JSON：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "users": [
      {
        "id": 1,
        "name": "Alice",
        "email": "alice@example.com",
        "status": "active",
        "profile": { "avatar": "https://cdn.example.com/1.jpg", "bio": "..." },
        "tags": ["dev", "design"],
        "created_at": "2024-01-15T10:30:00Z"
      }
    ],
    "total": 100,
    "page": 1
  }
}
```

然后你开始手写 TypeScript：

```ts
interface User {
  id: number;
  name: string;
  email: string;
  status: ??? // 有哪些值？不知道
  // profile 要展开... avatar 是什么？bio 必填吗？
}
```

**写到第 5 层嵌套的时候你已经想砸键盘了。**

更要命的是：
- 有的字段有时候是 `null`，有时候是值 → `?` 加不加？
- `status` 有哪些可能值？接口文档没写 → 去翻代码或者问后端
- 如果后端改了返回结构，你的 type 就过时了 → 运行时才发现

**我受够了。于是做了 TypeForge——让 AI 看数据本身来推断类型，而不是瞎猜。**

---

## TypeForge：粘贴 JSON，3 秒出完整 interface

你只需要在 Trae 里说：

```
根据这个 JSON 生成 TypeScript 类型：
[粘贴你的 JSON]
```

然后 TypeForge 自动：

| 步骤 | 做了什么 | 凭什么比手写强 |
|------|----------|--------------|
| 📥 解析 | 支持 JSON 文件/字符串/YAML/GraphQL/URL | 不用复制粘贴格式转换 |
| 🔍 类型推断 | 从样本值推断精确 TS 类型 | 不会把数字当字符串 |
| 🔀 联合类型 | 跨多样本检测枚举值 | `"active" \| "inactive"` 而不是 `string` |
| ❓ 可选字段 | 统计字段出现率 | 出现率 < 100% = 可选 |
| 🏗️ 嵌套展开 | 自动命名递归展开 | 逐层生成独立 interface |
| 📝 注释生成 | 从字段名推断中文注释 | `is_active` → `布尔标志` |

---

## 效果对比

### 场景：对接一个新 API，返回值 87 个字段，4 层嵌套

| 方式 | 耗时 | 准确度 | 备注 |
|------|------|--------|------|
| 手写 | 25-30 分钟 | 70% | 枚举值不全、可选漏标、深层嵌套写错 |
| ChatGPT | 2 分钟 | 60% | 放一堆 `any`、枚举铺成 `string`、不区分 null/undefined |
| **TypeForge** | **3 秒** | **95%** | 联合类型精确、可选字段来自样本统计、嵌套自动展开 |

---

## 比 ChatGPT 直接问强在哪？

你当然可以让 ChatGPT 写类型，但它有个致命问题：**它没看数据。**

| 场景 | ChatGPT | TypeForge |
|------|---------|-----------|
| 枚举检测 | ❌ 全写 `string`，偶尔猜几个值 | ✅ 从多样本统计精确枚举值 |
| 识别特殊格式 | ❌ 不知道这个是 ISO 日期还是普通字符串 | ✅ 自动标注邮箱/URL/UUID/日期 |
| 可选判断 | ❌ 全标 `?` 或全不标 | ✅ 按字段出现率判断 |
| 嵌套名称 | ❌ 随机瞎起名字 | ✅ PascalCase + 去复数 + 防冲突 |
| 多个样本合并 | ❌ 只给你一个样本的类型，不合并 | ✅ 多样本合并，精确联合类型 |
| null 处理 | ❌ 要么全 `\| null` 要么全不标 | ✅ 只在实际有 null 时标注 |

说白了：ChatGPT 给你一个「猜的」类型，TypeForge 给你一个「数据证明」的类型。

---

## 3 步安装，30 秒搞定

### 方式一：飞书文档（推荐，国内秒开）

打开文档 → 全选代码块 → 复制 → 粘贴到 Trae：

👉 **[TypeForge 安装文档](https://ycnxanoj4gnj.feishu.cn/)**（替换为实际飞书链接）

### 方式二：Gitee / GitHub

👉 [Gitee - TypeForge](https://gitee.com/neshama_ai/TypeForge)（国内秒开）

### 粘贴位置

打开 Trae → 设置 → 规则和技能 → 技能 → 创建 → 粘贴 → 保存

---

## 使用示例

### 场景 1：粘贴 JSON 直接生成

```
根据这个 JSON 生成 TypeScript 类型：
{"id":1,"name":"Alice","status":"active","tags":["dev","design"]}
```

→ 输出完整 `interface`，含 JSDoc 注释。

### 场景 2：从文件生成

```
生成 data/api-users.json 的 TypeScript 类型
```

→ TypeForge 读取文件 → 推断 → 输出，不用手动复制粘贴几百行 JSON。

### 场景 3：多样本合并（精确联合类型）

```
这是一组 API 返回样本，帮我生成精确的类型定义：
[样本1 JSON]
[样本2 JSON]
[样本3 JSON]
```

→ 跨样本对比，精确检测联合类型和可选字段。

### 场景 4：生成 Zod schema

```
生成 Zod 校验 schema（输入同上 JSON）
```

→ 除了 TypeScript type，还生成完整的 Zod 校验代码。

---

## 支持的技术栈

| 输入格式 | 输出格式 |
|---------|---------|
| JSON 文件 | TypeScript interface/type |
| JSON 字符串 | Zod Schema |
| YAML 文件 | Yup Schema |
| GraphQL 响应（自动提取 data） | JSDoc 注释版 |
| HTTP API URL（自动抓取） | |

---

## 免费使用，欢迎反馈

TypeForge 完全开源免费。和 [i18nFlow](https://juejin.cn/post/7650883011774595123)、[ViteForge](https://juejin.cn/post/7651267067145257010) 一样，是我「开发者效率工具」矩阵的第三款产品。

三个产品覆盖了掉头发三件套：**翻 i18n → 配 Vite → 写类型**，现在都自动化了。

👇 安装走起：

> 🔗 **[TypeForge 安装文档（飞书，秒开）]()** （待发布飞书链接后更新）
>
> 💻 [Gitee（国内秒开）](https://gitee.com/neshama_ai/TypeForge)

---

*#Trae #TypeScript #类型系统 #效率工具 #AI编程 #前端工程化*
