# 多 Agent 共享入口

用户级入口使本机 Copilot、Claude Code、Codex、Gemini CLI 和 Pi 在各 Repo 引用中央 brain，
不需要向各项目复制全套规则、会话或数据库。项目规范继续生效。

```powershell
python tools/brain/bootstrap.py
python tools/brain/bootstrap.py --apply
```

默认预览；安装保留原指令和首次备份，重复执行不漂移。Pi/Codex 已有同层 override 时更新 override。

## 在另一台设备启用 Pi

先在该设备 clone 或更新仓库，然后在仓库根目录执行：

```powershell
python tools/brain/bootstrap.py --agent pi
python tools/brain/bootstrap.py --agent pi --apply
```

安装器按当前 checkout 写入 Brain 路径，按 `PI_CODING_AGENT_DIR` 或默认用户目录更新 Pi 的全局入口，并注册 `/skill:ste-zh`。新会话会读取默认沟通规则；打开的会话运行 `/reload` 后核对命令能否发现。首次安装或移动 checkout 后需运行安装器；若仍保留旧 checkout，请从 Pi 的 `settings.json` 移除旧的 `ste-zh` 路径，避免重名。路径不变时，之后只需更新仓库并让 Pi 重新加载。Git 推送不会替另一台设备拉取或安装，也不会复制认证、会话或私有数据。

其他 Agent 可通过各自的全局入口读取相同的简体中文沟通规则，不保证提供 Pi 专属命令。禁用全局指令或 Skill 的运行时、云端和 IDE 扩展仍须单独验证。

历史流程与发布契约见 [CRONTAB.md](CRONTAB.md) 和 `rules/WORKSPACE.md`。
Git 历史已有 Pi 采集、局部脱敏、串行日周维护与安全知识提交推送；
维护前必须同步远端，不能仅凭旧工作树重建已存在的方案。
私有队列留在 `.local`，审阅通过的通用方法归入正式 skills/axioms 后提交推送，
不能用私有摘要或按日公开报告代替知识落地。
