# zhenluo-writing

用于按个人技术博客风格完成「调研 → 规划 → 撰写 → 校验」的 Agent Skill，融合了连续文献调研写作流程与冷静第三人称的硬性文风约束，适用于 AI/Agent 工程拆解、系统架构分析、论文综述与科学 AI 技术长文。

## 目录结构

```text
zhenluo-writing/
├── SKILL.md                          # 核心工作流、标题纪律与硬性文风边界
├── agents/
│   └── openai.yaml                   # Codex UI 元数据
├── references/
│   ├── voice-and-samples.md          # 冷静第三人称与可选实验笔记口径校准、反例改写
│   └── blog-site-format.md           # 静态博客 frontmatter、KaTeX 与排版宽度约束
└── scripts/
    └── audit_draft.py                # 确定性文风、公式、表格/代码块宽度与引用闭环校验脚本
```

## 安装

使用 `skills` CLI 安装：

```bash
npx skills add TTAWDTT/zhenluo-writing
```

或手动复制到本机技能目录（Codex / Claude Code / Cursor）：

```bash
# Codex
git clone https://github.com/TTAWDTT/zhenluo-writing.git ~/.codex/skills/zhenluo-writing

# 通用 ~/.agents/skills
git clone https://github.com/TTAWDTT/zhenluo-writing.git ~/.agents/skills/zhenluo-writing
```

## 内置校验脚本

对任意 Markdown 博客草稿运行自动检查（检测第二人称、禁用口癖、感叹号、破折号、货币 `$` 破坏 KaTeX、问句小标题、超宽表格/代码块与正文 `[N]` 引用闭环）：

```bash
python3 scripts/audit_draft.py path/to/post.md
# 第一人称个人实验复盘模式：
python3 scripts/audit_draft.py --register note path/to/note.md
```
