import subprocess
import sys

# 目标脚本路径
target_script = r"C:\Users\wucha\Desktop\AI_paper_ascii\paper20_official_cs_run.py"

print(f"Running script: {target_script}")

try:
    # 使用 python -u 运行目标脚本，实时输出
    process = subprocess.Popen(
        [sys.executable, "-u", target_script],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding='utf-8',
        errors='replace'  # 避免编码错误导致崩溃
    )
    
    # 实时打印输出
    for line in process.stdout:
        print(line, end='')
        
    process.wait()
    print(f"\nScript finished with exit code: {process.returncode}")
    
except Exception as e:
    print(f"Error running script: {e}")

