#!/bin/sh
# Finder does not start in the project directory and may not inherit a login PATH.
fail() {
    printf '%s\n' "$1" >&2
    if [ -t 0 ] && [ -z "${MILKFROG_NO_PAUSE:-}" ]; then
        printf '按回车键关闭。' >&2
        IFS= read -r reply
    fi
    exit "$2"
}
cd -P "$(dirname "$0")" || fail '无法访问游戏目录。请先完整解压项目。' 1
path_py=$(command -v python3 || :)
# Avoid launching Apple's command-line-tools installer just to probe its stub.
if [ "$path_py" = /usr/bin/python3 ] && [ "$(uname -s)" = Darwin ] && ! /usr/bin/xcode-select -p >/dev/null 2>&1; then
    path_py=
fi
for py in .venv/bin/python .milkfrog-venv/bin/python "$path_py" /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
    if [ -x "$py" ] && "$py" -c 'import sys; sys.exit(sys.version_info < (3, 11))' >/dev/null 2>&1; then
        "$py" -X utf8 launcher.py "$@"
        rc=$?
        [ "$rc" -eq 0 ] || fail '启动失败，错误信息见上方。' "$rc"
        exit 0
    fi
done
fail '未找到 Python 3.11 或更高版本。请从 https://www.python.org/downloads/ 安装后重新双击。' 1
