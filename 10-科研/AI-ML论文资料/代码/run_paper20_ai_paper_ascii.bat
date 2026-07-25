@echo off
chcp 65001 >nul
REM 同步到 ASCII 目录运行，保证输出 pkl / log 都落在同一目录
cd /d "C:\Users\wucha\Desktop\AI写论文"
echo Working dir: %cd%
REM 运行 paper20_official_cs_run.py（实时输出）
python -u paper20_official_cs_run.py
pause

