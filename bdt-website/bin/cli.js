#!/usr/bin/env node
/**
 * npx launcher for the Python MCP server.
 *
 * Usage:
 *   npx -y @takingwang/website-mcp
 *   npx -y /absolute/path/to/mcp/bdt-website
 */
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");

function exists(filePath) {
  try {
    fs.accessSync(filePath, fs.constants.F_OK);
    return true;
  } catch {
    return false;
  }
}

/** True only if this entry can actually run on the current OS. */
function isRunnableEntry(filePath) {
  if (!exists(filePath)) return false;
  const base = path.basename(filePath).toLowerCase();
  if (process.platform === "win32") {
    return base.endsWith(".exe") || base.endsWith(".cmd") || base.endsWith(".bat");
  }
  // macOS / Linux: never try to spawn a Windows .exe (e.g. copied .venv from Windows)
  if (base.endsWith(".exe") || base.endsWith(".cmd") || base.endsWith(".bat")) {
    return false;
  }
  try {
    fs.accessSync(filePath, fs.constants.X_OK);
    return true;
  } catch {
    // Some venv scripts are not marked executable but are still valid shebang scripts.
    try {
      const fd = fs.openSync(filePath, "r");
      const buf = Buffer.alloc(2);
      fs.readSync(fd, buf, 0, 2, 0);
      fs.closeSync(fd);
      return buf[0] === 0x23 && buf[1] === 0x21; // "#!"
    } catch {
      return false;
    }
  }
}

function warnIfForeignVenv() {
  const winMarker = path.join(ROOT, ".venv", "Scripts");
  const unixMarker = path.join(ROOT, ".venv", "bin");
  if (process.platform !== "win32" && exists(winMarker) && !exists(unixMarker)) {
    console.error(
      "[bdt-website-mcp] 检测到 Windows 版 .venv（含 Scripts/），当前是 macOS/Linux，已忽略。\n" +
        "  建议删除后重建: rm -rf \"" + path.join(ROOT, ".venv") + "\"\n" +
        "  将自动使用本机 Python/.npx-venv 启动。",
    );
  }
  if (process.platform === "win32" && exists(unixMarker) && !exists(winMarker)) {
    console.error(
      "[bdt-website-mcp] 检测到 Unix 版 .venv（含 bin/），当前是 Windows，已忽略。\n" +
        "  建议删除后重建: rmdir /s /q \"" + path.join(ROOT, ".venv") + "\"",
    );
  }
}

function which(cmd) {
  const probe = process.platform === "win32" ? "where" : "which";
  const result = spawnSync(probe, [cmd], { encoding: "utf8" });
  if (result.status !== 0) return null;
  const line = (result.stdout || "").split(/\r?\n/).map((s) => s.trim()).find(Boolean);
  return line || null;
}

/** Resolve a real python.exe (Windows often only has `py` launcher, not `python` on PATH). */
function resolvePythonBin() {
  const candidates = [
    "python3.12",
    "python3.11",
    "python3.10",
    "python3",
    "python",
  ];
  for (const cmd of candidates) {
    const hit = which(cmd);
    if (hit) return hit;
  }

  if (process.platform === "win32") {
    const py = which("py");
    if (py) {
      for (const ver of ["-3.12", "-3.11", "-3.10", "-3"]) {
        const probe = spawnSync(py, [ver, "-c", "import sys; print(sys.executable)"], {
          encoding: "utf8",
        });
        if (probe.status === 0) {
          const exe = (probe.stdout || "").trim().split(/\r?\n/).find(Boolean);
          if (exe && exists(exe)) return exe;
        }
      }
    }
  }
  return null;
}

function run(command, args, opts = {}) {
  return new Promise((resolve) => {
    const child = spawn(command, args, {
      stdio: "inherit",
      env: process.env,
      cwd: opts.cwd || ROOT,
      shell: opts.shell === true,
    });
    child.on("error", (err) => {
      console.error(`[bdt-website-mcp] failed to start ${command}: ${err.message}`);
      resolve(1);
    });
    child.on("exit", (code, signal) => {
      if (signal) {
        resolve(1);
        return;
      }
      resolve(code ?? 1);
    });
  });
}

function ensureUvProject() {
  const uv = which("uv");
  if (!uv) return null;
  return uv;
}

async function ensurePythonEnvWithUv(uvPath) {
  const sync = spawnSync(
    uvPath,
    ["sync", "--directory", ROOT],
    { encoding: "utf8", env: process.env },
  );
  if (sync.status !== 0) {
    console.error(sync.stderr || sync.stdout || "[bdt-website-mcp] uv sync failed");
    return false;
  }
  return true;
}

function platformVenvPaths(venvRoot) {
  if (process.platform === "win32") {
    return {
      python: path.join(venvRoot, "Scripts", "python.exe"),
      entry: path.join(venvRoot, "Scripts", "bdt-website-mcp.exe"),
      nativeMarker: path.join(venvRoot, "Scripts"),
      foreignMarker: path.join(venvRoot, "bin"),
    };
  }
  return {
    python: path.join(venvRoot, "bin", "python"),
    entry: path.join(venvRoot, "bin", "bdt-website-mcp"),
    nativeMarker: path.join(venvRoot, "bin"),
    foreignMarker: path.join(venvRoot, "Scripts"),
  };
}

function removeDirSafe(dirPath) {
  try {
    fs.rmSync(dirPath, { recursive: true, force: true });
  } catch (err) {
    console.error(`[bdt-website-mcp] 无法删除目录 ${dirPath}: ${err.message}`);
  }
}

async function ensurePythonEnvWithPip(pythonBin) {
  const marker = path.join(ROOT, ".npx-venv");
  const { python: venvPython, entry, nativeMarker, foreignMarker } = platformVenvPaths(marker);

  // Cross-OS copy: Windows Scripts/ on Mac (or reverse) → wipe and recreate
  if (exists(marker) && exists(foreignMarker) && !exists(nativeMarker)) {
    console.error(
      `[bdt-website-mcp] .npx-venv 来自其他系统，正在删除并按当前系统重建…`,
    );
    removeDirSafe(marker);
  }

  if (!isRunnableEntry(entry)) {
    if (exists(marker) && !exists(venvPython)) {
      removeDirSafe(marker);
    }
    const venv = spawnSync(pythonBin, ["-m", "venv", marker], {
      encoding: "utf8",
      env: process.env,
    });
    if (venv.status !== 0) {
      console.error(venv.stderr || "[bdt-website-mcp] python -m venv failed");
      return null;
    }
    const pipInstall = spawnSync(
      venvPython,
      ["-m", "pip", "install", "-e", ROOT],
      { encoding: "utf8", env: process.env },
    );
    if (pipInstall.status !== 0) {
      console.error(pipInstall.stderr || "[bdt-website-mcp] pip install failed");
      return null;
    }
  }
  return isRunnableEntry(entry) ? entry : null;
}

function resolveLocalVenvEntry() {
  // Only accept venv layout for the CURRENT OS (avoid running .exe on macOS).
  const dirs = [".venv", ".npx-venv"];
  for (const dir of dirs) {
    const { entry } = platformVenvPaths(path.join(ROOT, dir));
    if (isRunnableEntry(entry)) return entry;
  }
  return null;
}

async function main() {
  warnIfForeignVenv();

  const localEntry = resolveLocalVenvEntry();
  if (localEntry) {
    process.exit(await run(localEntry, process.argv.slice(2)));
  }

  const uv = ensureUvProject();
  if (uv) {
    const ok = await ensurePythonEnvWithUv(uv);
    if (ok) {
      process.exit(
        await run(uv, ["run", "--directory", ROOT, "bdt-website-mcp", ...process.argv.slice(2)]),
      );
    }
  }

  const python = resolvePythonBin();
  if (!python) {
    console.error(
      "[bdt-website-mcp] 需要 Python 3.10+ 或安装 uv (https://docs.astral.sh/uv/).\n" +
        "Windows 可将 Python 安装目录加入 PATH，或确保可用 `py -3`。\n" +
        "推荐安装 uv: https://docs.astral.sh/uv/getting-started/installation/",
    );
    process.exit(1);
  }

  const entry = await ensurePythonEnvWithPip(python);
  if (!entry) {
    console.error("[bdt-website-mcp] 无法准备 Python 运行环境");
    process.exit(1);
  }
  process.exit(await run(entry, process.argv.slice(2)));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
