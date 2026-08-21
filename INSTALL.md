# 八达通「保存资讯」环境安装说明（Windows / Mac）

本文给同事安装 **Skill + MCP** 用。  
MCP 需要两套运行时：

| 环境 | 作用 | 是否必须 |
|------|------|----------|
| **Node.js ≥ 18** | 用 `npx` 启动 MCP 包 | 必须 |
| **Python ≥ 3.10**（或 uv） | 真正运行 MCP 工具 | 必须 |

> 业务逻辑在 Python；Node 只负责一键启动。两个都要装齐，缺一个常见报错：`MCP error -32000: Connection closed`。

仓库 / Skill：https://github.com/wlxtaking/skills  
MCP npm 包：https://www.npmjs.com/package/@takingwang/website-mcp

---

## 一、Windows 安装环境

### 1. 安装 Node.js

1. 打开：https://nodejs.org/  
2. 下载 **LTS** 版本并安装（勾选 “Add to PATH”）  
3. **重新打开** PowerShell，检查：

```powershell
node -v
npm -v
npx -v
```

应显示 `v18` 及以上。

### 2. 安装 Python

**方式 A（推荐）：官网安装**

1. 打开：https://www.python.org/downloads/  
2. 安装 **3.12**（或 3.10 / 3.11）  
3. 安装界面务必勾选：**Add python.exe to PATH**  
4. 重新打开 PowerShell：

```powershell
python --version
# 若上面失败，试：
py -3 --version
```

**方式 B：Microsoft Store**

在商店搜 “Python 3.12” 安装，再在终端执行上面的检查命令。

### 3.（可选）安装 uv

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

装完重开终端，执行 `uv --version`。

---

## 二、Mac 安装环境

### 1. 安装 Homebrew（没有的话）

打开「终端」：

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Apple Silicon 装完后，按提示把 brew 加入 PATH（终端会打印两行 `echo` / `eval`，照做即可）。

### 2. 安装 Node.js

```bash
brew install node
node -v
npm -v
npx -v
```

需 ≥ 18。

### 3. 安装 Python

```bash
brew install python@3.12
python3 --version
```

需 ≥ 3.10。

### 4.（可选）安装 uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv --version
```

---

## 三、安装 Skill（两端相同）

```bash
# Cursor
npx skills add wlxtaking/skills --skill bdt-website -g -y

# WorkBuddy / CodeBuddy
npx skills add wlxtaking/skills --skill bdt-website -g -y --agent codebuddy
```

---

## 四、配置 MCP

### Windows（WorkBuddy / Cursor）

配置文件常见位置：

- `C:\Users\<用户名>\.codebuddy\.mcp.json`
- 或项目下 `.mcp.json`

写入：

```json
{
  "mcpServers": {
    "bdt-website": {
      "type": "stdio",
      "command": "npx.cmd",
      "args": [
        "-y",
        "--registry",
        "https://registry.npmjs.org/",
        "@takingwang/website-mcp@0.1.3"
      ],
      "env": {
        "BDT_ERP_BASE_URL": "https://erptestdev.8dt.com/supply/",
        "BDT_ERP_SECRET": "替换成你的secret",
        "BDT_ERP_CLIENT_ID": "替换成你的clientId",
        "BDT_ERP_CU_ID": "替换成你的cuId",
        "BDT_ERP_USER_ID": "替换成你的userId",
        "BDT_ERP_DC": "替换成你的dc",
        "BDT_ERP_PREVIEW_BASE_URL": "https://test.8dt.com/news/"
      }
    }
  }
}
```

注意：Windows 用 **`npx.cmd`**。

### Mac（WorkBuddy / Cursor）

配置文件常见位置：

- `~/.codebuddy/.mcp.json`
- 或项目下 `.mcp.json`

写入：

```json
{
  "mcpServers": {
    "bdt-website": {
      "type": "stdio",
      "command": "npx",
      "args": [
        "-y",
        "--registry",
        "https://registry.npmjs.org/",
        "@takingwang/website-mcp@0.1.3"
      ],
      "env": {
        "BDT_ERP_BASE_URL": "https://erptestdev.8dt.com/supply/",
        "BDT_ERP_SECRET": "替换成你的secret",
        "BDT_ERP_CLIENT_ID": "替换成你的clientId",
        "BDT_ERP_CU_ID": "替换成你的cuId",
        "BDT_ERP_USER_ID": "替换成你的userId",
        "BDT_ERP_DC": "替换成你的dc",
        "BDT_ERP_PREVIEW_BASE_URL": "https://test.8dt.com/news/",
        "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
      }
    }
  }
}
```

注意：Mac 用 **`npx`**（不是 `npx.cmd`），并建议带上 `PATH`。

密钥向管理员索取；不要提交到公开仓库。

---

## 五、启动与验证

1. **完全退出**并重新打开 WorkBuddy / Cursor  
2. MCP 管理里找到 `bdt-website` → 点 **重连**  
3. 第一次启动可能要 **1～2 分钟**（下载包、装 Python 依赖）  
4. 成功后状态为可用（无红点 / 无 Connection closed）

### 终端自测（可选但推荐）

**Windows PowerShell：**

```powershell
$env:BDT_ERP_BASE_URL="https://erptestdev.8dt.com/supply/"
$env:BDT_ERP_SECRET="你的secret"
$env:BDT_ERP_CLIENT_ID="你的clientId"
$env:BDT_ERP_CU_ID="你的cuId"
$env:BDT_ERP_USER_ID="你的userId"
$env:BDT_ERP_DC="你的dc"

npx -y --registry https://registry.npmjs.org/ @takingwang/website-mcp@0.1.3
```

**Mac 终端：**

```bash
export BDT_ERP_BASE_URL="https://erptestdev.8dt.com/supply/"
export BDT_ERP_SECRET="你的secret"
export BDT_ERP_CLIENT_ID="你的clientId"
export BDT_ERP_CU_ID="你的cuId"
export BDT_ERP_USER_ID="你的userId"
export BDT_ERP_DC="你的dc"

npx -y --registry https://registry.npmjs.org/ @takingwang/website-mcp@0.1.3
```

- 正常：进程一直挂着不退出 → `Ctrl+C` 结束  
- 异常：立刻退出并打印报错 → 把报错发给管理员  

对话里可试：「帮我查询资讯栏目」。

---

## 六、常见问题

| 现象 | 处理 |
|------|------|
| `Connection closed` | 检查 `node`、`python`/`python3`/`py -3` 是否在终端可用；Mac 确认 `env.PATH`；重连并多等一会儿 |
| Windows 用了 `npx` 失败 | 改成 `npx.cmd` |
| Mac 用了 `npx.cmd` | 改成 `npx` |
| 找不到 python | Windows 重装并勾选 PATH，或用 `py -3`；Mac 执行 `brew install python@3.12` |
| 第一次很慢 | 正常，在装依赖；不要立刻判定失败 |
| 不建议 | 把本地拷贝的文件夹路径写进 `args`（尤其 Mac GUI 下容易挂）；优先用 npm 包名 |

---

## 七、给管理员的检查清单（对方装完可对照）

对方发你这几条命令的输出即可判断：

**Windows：**

```powershell
node -v
npm -v
python --version
py -3 --version
```

**Mac：**

```bash
node -v
npm -v
python3 --version
which node
which python3
```

---

## 八、最短转发版

> 1. 装 **Node.js LTS** 和 **Python 3.10+**（Mac：`brew install node python@3.12`）  
> 2. 装 Skill：`npx skills add wlxtaking/skills --skill bdt-website -g -y`  
> 3. 配置 MCP：用 `@takingwang/website-mcp@0.1.3`  
>    - Windows：`command` 用 `npx.cmd`  
>    - Mac：`command` 用 `npx`，并加 Homebrew 的 `PATH`  
> 4. 重启客户端，MCP 点重连，首次等 1～2 分钟  
> 5. 文档与示例：https://github.com/wlxtaking/skills  
