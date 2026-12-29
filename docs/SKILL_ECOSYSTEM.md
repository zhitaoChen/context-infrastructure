# Public Skill Ecosystem

`context-infrastructure` 本身保持轻量：通用工作方法、工程原则和跨项目流程直接放进 `rules/skills/`；带重型外部 CLI、系统依赖或平台绑定（如 CDP 浏览器、特定第三方服务）的能力按需安装，不整体复制进本仓库。

## 安装协议

需要把外部 public skill repo 接入当前 workspace 时，将以下协议连同目标仓库 URL 交给 coding agent：

```text
Install this public skill repo into my workspace:
<GitHub URL>

Start from my workspace AGENTS.md or CLAUDE.md. Follow any WORKSPACE.md or skills/INDEX.md routing rules. Clone or vendor the repo under an appropriate project directory. Expose exactly one root skill to my global skill index or agent instructions. Keep private aliases, local paths, credentials, endpoint defaults, and business context in a local overlay, not in the public repo.
```

## 当前在用的外部 Skill

| 方向 | Repo | 能力与使用边界 |
|---|---|---|
| Browser automation (CDP) | [web-access](https://github.com/eze-is/web-access) | 基于 CDP Proxy 直连本机 Chromium 浏览器（Chrome/Edge）携带登录态执行网页读取、DOM 交互、跨站 iframe 与视频截帧，并支持书签/历史检索；普通公网搜索与静态抓取仍优先使用 `pi-web-access`。 |

## 更多上游参考

如需浏览原作者整理的完整外部工具目录（覆盖 macOS、音视频、硬件、云服务等 60+ 独立仓库），直接查阅上游文档：
- [grapeot/context-infrastructure `docs/SKILL_ECOSYSTEM.md`](https://github.com/grapeot/context-infrastructure/blob/main/docs/SKILL_ECOSYSTEM.md)
