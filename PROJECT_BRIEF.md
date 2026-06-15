# TypeForge 项目简报

## 项目概要

- **项目名**：TypeForge
- **定位**：JSON → TypeScript 类型自动推断 Trae Skill
- **一句话**：粘贴 JSON，3 秒出完整 TypeScript interface（含联合类型、可选字段、JSDoc 注释）
- **目标用户**：所有写 TypeScript 的开发者，特别是对接后端 API 多的前端

## 核心功能

1. 从 JSON 值自动推断 TypeScript 类型（string/number/boolean/null）
2. 跨多样本检测联合类型（`"pending" | "success" | "failed"`）
3. 智能标记可选字段和 nullable 字段
4. 嵌套对象自动展开为独立 interface（自动命名、去复数）
5. 自动生成中文 JSDoc 注释（从字段名模式匹配）
6. 可选生成 Zod / Yup 校验 schema
7. 支持多输入格式：JSON 文件/字符串/YAML/GraphQL 响应/HTTP URL
8. 特殊格式识别（ISO 日期、邮箱、URL、UUID、Base64）

## 差异化

- 不是"给一个通用 interface 模板"，而是从真实数据推断精确类型
- 多样本合并 → 联合类型检测（通用 AI 经常把枚举值铺成 `string`）
- 可选字段从样本覆盖率推断（出现率 < 100% = 可选），而不是猜
- 自动命名嵌套类型（User → Users → Users[] → UserType），避免 `any`

## 定价

- 免费版：基础类型推断 + 3 层嵌套 + JSDoc 注释
- Pro 版：29.9 元，无限嵌套深度 + Zod/Yup schema + 批量 API 文档处理

## 技术架构

```
TypeForge/
├── SKILL.md                         → 核心 Skill 定义
├── README.md                        → 用户文档
├── PROJECT_BRIEF.md                 → 项目上下文
├── scripts/
│   ├── parse_input.py               → 输入解析（6 种格式）
│   └── infer_types.py               → 类型推断 + 代码生成
├── assets/
├── references/
│   ├── type_inference_rules.md      → 推断规则参考
│   └── edge_cases.md                → 边界情况与故障排除
└── examples/
```

## 与产品矩阵关系

开发效率工具 Skill 矩阵第三个产品：

| # | 产品 | 领域 |
|---|------|------|
| 1 | i18nFlow | 翻译/国际化 |
| 2 | ViteForge | 构建配置 |
| 3 | **TypeForge** | **类型生成** |

三个产品覆盖开发者最花时间的三个非编码环节，共用分发策略（掘金 + 飞书 + Gitee/GitHub）。
