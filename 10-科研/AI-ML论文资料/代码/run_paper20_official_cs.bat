@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================================
echo Paper 20 Actions + Official Cross-Subject (NTU RGB+D 120)
echo 窗口: 30帧 (30FPS≈1秒) | 模板: K=12 | Hybrid LinUCB
echo ============================================================
echo.

echo 正在运行：paper20_official_cs_run.py
echo.

python paper20_official_cs_run.py

echo.
echo ============================================================
echo 运行结束。
echo 输出文件：
echo  - paper20_templates_official_cs.pkl
echo  - paper20_results_official_cs.pkl
echo ============================================================
echo.
if /i "%1"=="--no-pause" goto :eof
pause
