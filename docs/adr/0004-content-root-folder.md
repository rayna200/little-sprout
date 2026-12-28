# ADR-0004: 幼儿内容统一放在独立 `content/` 根目录

- 状态：Accepted
- 日期：2026-12-28

## 背景

项目要求所有幼儿相关内容与 Alice、ChemAI 彻底分开，并方便审阅、版本管理和替换。之前技术架构草案把内容放在 `backend/content/`，会把领域内容与代码耦合在一起。

## 决定

1. 项目 `F:\little-sprout` 是独立目录，不与 Alice/ChemAI 混放。
2. 所有幼儿领域内容（指南摘录、活动模板、规则数据、来源元数据等）统一放在项目根目录 `content/`：
   ```text
   content/
     README.md
     guidelines/
     templates/
     safety_rules.yaml（实施时生成）
   ```
3. `docs/` 只放产品/设计/规范文档；`content/` 只放内容数据与来源，不放业务代码。
4. 内容不包含真实儿童个人信息；不复制教材/绘本全文；模板初始状态为 `draft`，需教研复核。
5. `content/` 随代码版本管理；生成/审核/评测都读取同一份内容数据与 `source_id`。

## 后果

- 优点：内容边界清晰，便于替换/审阅/备份；不会污染 Alice/ChemAI。
- 约束：实施时 `backend` 通过相对路径读取根目录 `content/`；打包/Docker 需把 `content/` 挂载/复制进镜像。
