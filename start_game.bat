@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || goto :folder_error

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>&1
    if not errorlevel 1 goto :project_python
)
if exist ".milkfrog-venv\Scripts\python.exe" (
    ".milkfrog-venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>&1
    if not errorlevel 1 goto :managed_python
)
py -3 -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 goto :py_launcher
python -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 goto :path_python
echo 未找到 Python 3.11 或更高版本。请从 https://www.python.org/downloads/ 安装后重新双击。
set "rc=1"
goto :finish

:project_python
".venv\Scripts\python.exe" -X utf8 launcher.py %*
goto :result
:managed_python
".milkfrog-venv\Scripts\python.exe" -X utf8 launcher.py %*
goto :result
:py_launcher
py -3 -X utf8 launcher.py %*
goto :result
:path_python
python -X utf8 launcher.py %*
:result
set "rc=%errorlevel%"
:finish
popd
if not "%rc%"=="0" goto :error
exit /b 0
:folder_error
echo 无法访问游戏目录。请先完整解压项目。
set "rc=1"
:error
echo 启动失败，错误信息见上方。
if not defined MILKFROG_NO_PAUSE pause
exit /b %rc%
