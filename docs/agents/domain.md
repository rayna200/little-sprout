# Domain Docs

项目为单上下文仓库，领域文档约定如下。

## 开始工作前阅读

- 根目录 `GLOSSARY.md`
- `docs/adr/` 中与当前改动相关的 ADR（尤其是 0001–0004）
- 产品/技术依据：`docs/PRD-v0.2.md`、`docs/Architecture-v0.1.md`、`docs/Safety-Rules-v0.1.md`、`docs/Ethics-Threat-Model-v0.1.md`

## 文件结构

```text
/
├── GLOSSARY.md
├── content/                 # 所有幼儿领域内容（模板/指南/规则数据）
├── docs/
│   ├── adr/
│   ├── agents/
│   └── PRD-v0.2.md ...
├── openspec/
└── .scratch/                # 本地 issue tracker
```

## 术语与 ADR

- 命名使用 `GLOSSARY.md` 中的术语，不要自造同义词。
- 新决策若与现有 ADR 冲突，明确写出冲突并更新/新增 ADR，不要静默覆盖。
- 新增领域术语先补 GLOSSARY，再放进 PRD/代码/测试。
