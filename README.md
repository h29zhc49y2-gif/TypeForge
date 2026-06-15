# TypeForge ⚡

> 一个 Trae Skill，从 JSON 数据中自动推断并生成 TypeScript 类型定义。

[![Trae Skill](https://img.shields.io/badge/Trae-Skill-blue)](https://trae.com.cn)
[![Version](https://img.shields.io/badge/version-1.0.0-green)]()

## 这是什么？

TypeForge 是一个 Trae Skill，把你手头的 JSON 数据（API 返回值、配置文件、GraphQL 响应…）一键转成精确的 TypeScript 类型定义。

「粘贴 300 行 JSON」→ 3 秒出完整 interface，含联合类型、可选字段、JSDoc 注释。

## 核心能力

- ✅ 从 JSON 值自动推断 TypeScript 类型
- ✅ 跨多样本检测联合类型（`"active" | "inactive"`）
- ✅ 智能标记可选字段和 nullable 字段
- ✅ 嵌套对象自动展开为独立 interface
- ✅ 自动生成中文 JSDoc 注释
- ✅ 可选生成 Zod / Yup 校验 schema
- ✅ 支持多输入格式（JSON 文件/字符串/YAML/GraphQL/URL）
- ✅ 特殊格式识别（ISO 日期、邮箱、URL、UUID、Base64）

## 快速开始

### 安装

Trae 设置 → 规则和技能 → 技能 → 创建 → 粘贴 SKILL.md

### 使用

```
根据这个 JSON 生成 TypeScript 类型定义：
{"id":1,"name":"Alice","status":"active","tags":["dev","design"]}
```

或者直接给 API 返回值文件路径：

```
生成 data/users.json 的 TypeScript 类型
```

TypeForge 自动解析 → 推断 → 输出完整的 interface 定义。

## 效果对比

| 方式 | 100 行 JSON | 500 行 JSON |
|------|-----------|-----------|
| 手写 interface | 15-20 分钟 | 40-60 分钟 |
| ChatGPT | 需反复调整占位符 | 容易丢字段、类型不准 |
| **TypeForge** | **3 秒** | **5 秒** |

## 支持的技术栈

| 输入格式 | 输出格式 |
|---------|---------|
| JSON 文件 | TypeScript interface/type |
| JSON 字符串（粘贴） | TypeScript interface/type |
| YAML 文件 | Zod Schema |
| GraphQL 响应 | Yup Schema |
| HTTP API URL | JSDoc 注释版 |

## 定价

| | 免费版 | Pro 版 |
|------|------|------|
| 基础类型推断 | ✅ | ✅ |
| 联合类型检测 | ✅ | ✅ |
| JSDoc 注释 | ✅ | ✅ |
| 嵌套类型展开 | ✅（3层） | ✅（无限） |
| Zod/Yup 生成 | ❌ | ✅ |
| 大批量 API 文档批量处理 | ❌ | ✅ |
| 价格 | 免费 | 29.9 元 |
