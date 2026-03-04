@echo off
chcp 65001 >nul 2>&1
echo ==========================================
echo   学时达标分析工具 - Windows 构建脚本
echo ==========================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3 并勾选"Add Python to PATH"
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/4] 检测 Python 版本...
python --version
echo.

echo [2/4] 安装依赖包...
pip install PyQt5 openpyxl pyinstaller --quiet
if errorlevel 1 (
    echo [错误] 依赖安装失败，请检查网络连接
    pause
    exit /b 1
)
echo      依赖安装完成
echo.

echo [3/4] 正在构建可执行文件（约1-2分钟）...
if not exist output mkdir output
cd src
python -m PyInstaller --onefile --windowed --clean ^
    --name "学时达标分析工具" ^
    --hidden-import openpyxl ^
    --hidden-import openpyxl.cell ^
    --hidden-import openpyxl.styles ^
    --hidden-import calendar ^
    --distpath ..\output ^
    --workpath ..\build_temp ^
    --specpath ..\build_temp ^
    main.py
cd ..
echo.

echo [4/4] 清理临时文件...
if exist build_temp rmdir /s /q build_temp
echo.

if exist "output\学时达标分析工具.exe" (
    echo ==========================================
    echo   构建成功！
    echo   文件位置: output\学时达标分析工具.exe
    echo   双击即可运行，无需安装 Python
    echo ==========================================
) else (
    echo [错误] 构建失败，请检查上方错误信息
)
pause
