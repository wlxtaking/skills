# skills

八达通相关 Agent Skills（给 Cursor / WorkBuddy 用）。

**环境安装（Windows / Mac 完整步骤）：见 [INSTALL.md](./INSTALL.md)**

## 目录

| 目录 | 说明 | 依赖 MCP |
|------|------|----------|
| `bdt-website/` | 官网「保存资讯」 | `@takingwang/website-mcp` |

## 安装

```bash
# 全部
npx skills add wlxtaking/skills -g -y

# 只装保存资讯
npx skills add wlxtaking/skills --skill bdt-website -g -y

# WorkBuddy / CodeBuddy
npx skills add wlxtaking/skills --skill bdt-website -g -y --agent codebuddy
```

## MCP 配置

复制 [`bdt-website/mcp.example.json`](./bdt-website/mcp.example.json) 到本机 `mcp.json` / `.mcp.json`，填入 ERP 密钥后重连 MCP。

npm 包：https://www.npmjs.com/package/@takingwang/website-mcp
