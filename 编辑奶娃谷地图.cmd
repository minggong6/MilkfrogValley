@echo off
setlocal
cd /d "%~dp0"
set "QT_QPA_PLATFORM=windows"
set "editor=.venv\TiledTools\PFiles\Tiled\tiled.exe"
if not exist "%editor%" set "editor=%ProgramFiles%\Tiled\tiled.exe"
if not exist "%editor%" set "editor=tiled.exe"
start "" "%editor%" "data\maps\farm.tmj" "data\maps\town.tmj" "data\maps\forest.tmj"
