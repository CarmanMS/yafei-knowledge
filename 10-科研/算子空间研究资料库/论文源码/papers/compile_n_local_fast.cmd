@echo off
setlocal
cd /d "%~dp0"
pdflatex -interaction=batchmode -synctex=0 -draftmode n_local_theory_of_completely_nuclear_mapping_spaces.tex
if errorlevel 1 exit /b 1
pdflatex -interaction=batchmode -synctex=0 n_local_theory_of_completely_nuclear_mapping_spaces.tex
endlocal
