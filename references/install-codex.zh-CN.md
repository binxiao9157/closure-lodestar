# Closure Lodestar 在 Codex 中的安装说明

这份文档面向需要把 `closure-lodestar` 安装到本地 Codex 的用户。按步骤完成后，Codex 可以通过 `[$closure-lodestar]` 触发 Lodestar 外层计划和 Closure Lodestar 内层台账工作流。

## 适用范围

- 你已经安装并能运行 Codex。
- 你已经拿到 `closure-lodestar/` skill 目录的完整副本。
- 不需要额外安装 `recursive-closure-skill` 或原始 `lodestar` skill；运行所需能力已经是 `closure-lodestar` 的自有源码。

本文不覆盖 Codex 应用本身的安装。

## 最终目录结构

安装完成后，默认应存在以下目录：

```text
~/.codex/skills/
└── closure-lodestar/
    ├── SKILL.md
    ├── agents/
    ├── references/
    ├── scripts/
    └── templates/
```

`closure-lodestar` 默认调用：

```text
~/.codex/skills/closure-lodestar/scripts/closure_ledger.py
```

`--recursive-skill-dir` 和 `RECURSIVE_CLOSURE_SKILL_DIR` 是保留的兼容/调试入口；普通安装不需要设置。

## 安装步骤

### 1. 准备 Codex skills 目录

```bash
mkdir -p ~/.codex/skills
```

### 2. 安装 Closure Lodestar skill

将 `closure-lodestar` 目录复制到 Codex skills 目录：

```bash
cp -R /path/to/closure-lodestar ~/.codex/skills/closure-lodestar
```

如果目标目录已经存在，建议先备份再覆盖：

```bash
mv ~/.codex/skills/closure-lodestar ~/.codex/skills/closure-lodestar.backup.$(date +%Y%m%d%H%M%S)
cp -R /path/to/closure-lodestar ~/.codex/skills/closure-lodestar
```

### 3. 确认脚本可运行

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py --help
python3 ~/.codex/skills/closure-lodestar/scripts/closure_ledger.py --help
```

如果你的系统需要显式执行权限：

```bash
chmod +x ~/.codex/skills/closure-lodestar/scripts/*.py
```

## 验证安装

### 快速烟测

运行 Closure Lodestar 自带 smoke test：

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/smoke_test.py
```

成功时会看到类似输出：

```text
closure-lodestar smoke test passed
```

### 在临时工作区手动验证

```bash
tmpdir=$(mktemp -d)
cd "$tmpdir"

python3 ~/.codex/skills/closure-lodestar/scripts/closure.py init \
  --workspace . \
  --goal "验证 Closure Lodestar 安装" \
  --task "测试初始化::生成 Lodestar 文件和任务计划" \
  --task "测试台账::创建 recursive closure ledger"

python3 ~/.codex/skills/closure-lodestar/scripts/closure.py ledgers --workspace .
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py next --workspace . --json
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py check --workspace .
```

验证后应至少看到：

- `task_plan.md`
- `findings.md`
- `progress.md`
- `docs/plans/impl_plan_index.md`
- `.closure-lodestar/task-ledgers.json`
- `.complex-problems/`

`check` 在新建但未执行完的任务中会报告开放台账数量，这是正常的；只要没有 `error:` 且命令退出码为 `0`，安装就是可用的。

## 首次使用

在任意需要管理复杂任务的 Codex 对话里输入：

```text
[$closure-lodestar] 用 Closure Lodestar 管理这个复杂代码任务：<你的目标>
```

示例：

```text
[$closure-lodestar] 用 Closure Lodestar 管理这个复杂代码任务：为订单模块增加退款审核流程，并补齐测试和文档
```

Codex 会：

1. 初始化或读取 Lodestar 文件。
2. 为需要闭环追踪的任务创建 recursive ledgers。
3. 按 `ledger.py next` 一步一步执行。
4. 将 recursive 状态同步回 Lodestar `progress.md`。
5. 在任务闭合后进入 Lodestar Review。

## 常用命令

```bash
# 初始化项目计划
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py init --workspace . \
  --goal "Ship the requested complex code change" \
  --task "Implement feature::Build the core behavior" \
  --task "Verify delivery::Run tests and close gaps"

# 为 docs/plans/task_*.md 创建 recursive ledgers
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py ledgers --workspace .

# 查看当前 Lodestar 任务对应 ledger 的下一步
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py next --workspace . --json

# 同步 recursive 状态回 Lodestar progress.md
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py sync --workspace .

# 恢复/查看当前项目状态
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py recover --workspace .

# 检查安装和当前工作区状态
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py check --workspace .
```

开发/调试时，如果你想临时使用另一份兼容 ledger runtime：

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py check --workspace . \
  --recursive-skill-dir /path/to/recursive-runtime
```

或：

```bash
export RECURSIVE_CLOSURE_SKILL_DIR=/path/to/recursive-runtime
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py check --workspace .
```

## 升级

升级前先备份旧目录：

```bash
mv ~/.codex/skills/closure-lodestar ~/.codex/skills/closure-lodestar.backup.$(date +%Y%m%d%H%M%S)
cp -R /path/to/new/closure-lodestar ~/.codex/skills/closure-lodestar
python3 ~/.codex/skills/closure-lodestar/scripts/smoke_test.py
```

项目中的 `task_plan.md`、`progress.md`、`.closure-lodestar/` 和 `.complex-problems/` 位于各自工作区内，不在 skill 目录里。升级 skill 不会自动修改这些项目状态文件。

## 卸载

如果只卸载 Closure Lodestar：

```bash
rm -rf ~/.codex/skills/closure-lodestar
```

卸载 skill 不会删除任何项目工作区中的 Lodestar 或 recursive ledger 文件。

## 故障排查

### Codex 没有触发 `$closure-lodestar`

确认目录名和 `SKILL.md` 存在：

```bash
test -f ~/.codex/skills/closure-lodestar/SKILL.md
```

然后重新开启 Codex 对话，或在新消息中明确写出：

```text
[$closure-lodestar] 用 Closure Lodestar 管理这个任务：...
```

### 提示找不到 `ledger.py`

确认自有 ledger engine 随目录一起复制：

```bash
test -f ~/.codex/skills/closure-lodestar/scripts/closure_ledger.py
```

如果你是从不完整目录复制而来，请重新复制完整的 `closure-lodestar/` 目录。开发/调试时也可以临时覆盖 runtime 路径：

```bash
export RECURSIVE_CLOSURE_SKILL_DIR=/path/to/recursive-runtime
```

### `closure.py check` 报告有开放 ledgers

这通常不是安装失败，而是当前项目任务还没有执行完。继续运行：

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py next --workspace . --json
```

按返回的 `next_action` 继续推进，直到相关 ledger 返回 `next_action=none`。

### dashboard 无法渲染

dashboard 依赖 `scripts/render_dashboard.mjs` 和本机 Node.js。先确认：

```bash
node --version
test -f ~/.codex/skills/closure-lodestar/scripts/render_dashboard.mjs
```

如果只是使用 Lodestar 和 ledger 闭环，dashboard 失败不一定阻塞核心工作流。

## 安装成功标准

安装可认为成功，当且仅当：

- `~/.codex/skills/closure-lodestar/SKILL.md` 存在。
- `~/.codex/skills/closure-lodestar/scripts/closure_ledger.py` 存在。
- `python3 ~/.codex/skills/closure-lodestar/scripts/closure.py --help` 可运行。
- `python3 ~/.codex/skills/closure-lodestar/scripts/smoke_test.py` 通过。
- 在 Codex 对话中使用 `[$closure-lodestar] ...` 能触发该 skill 的流程。
