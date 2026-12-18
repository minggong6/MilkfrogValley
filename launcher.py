"""Start the local game without updating its source or changing system Python."""
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
MIN_PY = (3, 11)
ENV_PY = Path("Scripts/python.exe" if os.name == "nt" else "bin/python")
# An existing .venv is read-only to us. Install only in our own private venv.
MANAGED = ROOT / ".milkfrog-venv"
PROBE = """
import sys
import pygame
from PIL import Image, __version__
sys.exit(not (sys.version_info >= (3, 11) and getattr(pygame, 'IS_CE', False)
             and tuple(pygame.version.vernum) >= (2, 5, 6)
             and int(__version__.split('.')[0]) >= 11))
"""


def ready(exe):
    try:
        return subprocess.run([str(exe), "-X", "utf8", "-c", PROBE],
                              cwd=ROOT, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0
    except OSError:
        return False


def game_python():
    for exe in (ROOT / ".venv" / ENV_PY, MANAGED / ENV_PY, Path(sys.executable)):
        if exe.is_file() and ready(exe):
            return exe
    print("首次启动：准备独立游戏环境（需要联网下载依赖）。", flush=True)
    exe = MANAGED / ENV_PY
    if MANAGED.is_symlink() or (MANAGED.exists() and not (MANAGED / "pyvenv.cfg").is_file()):
        raise RuntimeError("启动目录 .milkfrog-venv 已被其他文件占用。请换到新的游戏目录后重试。")
    # Never clear environments or uninstall the similarly-named 'pygame' globally.
    verify = ("import pathlib, sys; p=pathlib.Path; "
              "sys.exit(not (sys.prefix != sys.base_prefix and "
              "p(sys.prefix).resolve() == p(sys.argv[1]).resolve()))")
    verify_cmd = [str(exe), "-I", "-c", verify, str(MANAGED)]
    try:
        valid = exe.is_file() and subprocess.run(verify_cmd).returncode == 0
    except OSError:
        valid = False
    if not valid:
        venv.EnvBuilder(with_pip=True).create(MANAGED)
        subprocess.run(verify_cmd, check=True)
    elif subprocess.run([str(exe), "-I", "-m", "pip", "--version"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        subprocess.run([str(exe), "-I", "-m", "ensurepip"], check=True)
    subprocess.run([str(exe), "-I", "-m", "pip", "--isolated", "--require-virtualenv",
                    "install", "--disable-pip-version-check", "-r", str(ROOT / "requirements.txt")],
                   cwd=ROOT, check=True)
    if not ready(exe):
        raise RuntimeError("游戏环境中无法加载 pygame-ce 或 Pillow。请检查上方错误后重试。")
    return exe


def main(args):
    if sys.version_info < MIN_PY:
        print("需要 Python 3.11 或更高版本：https://www.python.org/downloads/", file=sys.stderr)
        return 1
    try:
        exe = game_python()
        # Use the canonical entry point; keep --check-assets and --cinema intact.
        return subprocess.call([str(exe), "-X", "utf8", str(ROOT / "main.py"), *args], cwd=ROOT)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(f"启动失败：{exc}\n请确认游戏已完整解压到可写目录。首次安装依赖需要网络。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
