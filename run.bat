@echo off
chcp 65001 >nul 2>&1
setlocal enabledelayedexpansion

:: ============================================
:: Joule Auto Test 啟動腳本 (Windows)
:: 用法: run.bat [prompt_csv_file] [其他參數...]
:: ============================================

:: --------------------------------------------
:: 1. 檢查 Python 是否安裝
:: --------------------------------------------
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [錯誤] 未找到 Python，請先安裝 Python 3.12 以上版本
    echo 下載位址: https://www.python.org/downloads/
    pause
    exit /b 1
)

:: 確認 Python 版本 >= 3.12
for /f "tokens=2 delims= " %%v in ('python --version 2^>^&1') do set PYTHON_VER=%%v
for /f "tokens=1,2 delims=." %%a in ("%PYTHON_VER%") do (
    set MAJOR=%%a
    set MINOR=%%b
)
if %MAJOR% lss 3 (
    echo [錯誤] Python 版本過低（%PYTHON_VER%），需要 3.12 以上
    pause
    exit /b 1
)
if %MAJOR% equ 3 if %MINOR% lss 12 (
    echo [錯誤] Python 版本過低（%PYTHON_VER%），需要 3.12 以上
    pause
    exit /b 1
)
echo [OK] Python %PYTHON_VER%

:: --------------------------------------------
:: 2. 檢查 uv 是否安裝
:: --------------------------------------------
where uv >nul 2>&1
if %errorlevel% neq 0 (
    echo [警告] 未找到 uv，正在自動安裝...
    powershell -ExecutionPolicy ByPass -NoProfile -Command "irm https://astral.sh/uv/install.ps1 | iex"
    if %errorlevel% neq 0 (
        echo [錯誤] uv 安裝失敗，請手動安裝
        echo 安裝指令: powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
        pause
        exit /b 1
    )
    :: 重新載入 PATH（uv 安裝完可能需要）
    set "PATH=%USERPROFILE%\.local\bin;%USERPROFILE%\.cargo\bin;%PATH%"
    where uv >nul 2>&1
    if %errorlevel% neq 0 (
        echo [錯誤] uv 安裝完成但無法找到，請重新開啟命令列再試
        pause
        exit /b 1
    )
    echo [OK] uv 安裝成功
) else (
    echo [OK] uv 已安裝
)

:: --------------------------------------------
:: 3. 檢查 Google Chrome 是否安裝
:: --------------------------------------------
set CHROME_FOUND=0
if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" set CHROME_FOUND=1
if exist "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" set CHROME_FOUND=1
if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set CHROME_FOUND=1
if %CHROME_FOUND% equ 0 (
    echo [警告] 未偵測到 Google Chrome，Selenium 測試可能無法執行
    echo 下載位址: https://www.google.com/chrome/
) else (
    echo [OK] Google Chrome 已安裝
)

:: --------------------------------------------
:: 4. 同步虛擬環境與相依套件
:: --------------------------------------------
echo.
echo 正在同步相依套件...
uv sync
if %errorlevel% neq 0 (
    echo [錯誤] uv sync 失敗，請檢查 pyproject.toml
    pause
    exit /b 1
)
echo [OK] 相依套件同步完成

:: --------------------------------------------
:: 5. 檢查 secrets.yaml 是否存在
:: --------------------------------------------
set SECRETS_FILE=config\secrets.yaml
if not exist "%SECRETS_FILE%" (
    echo.
    echo [警告] 找不到 %SECRETS_FILE%
    if exist "config\secrets.yaml.example" (
        echo 正在從範例檔案建立...
        copy "config\secrets.yaml.example" "%SECRETS_FILE%" >nul
        echo [OK] 已建立 %SECRETS_FILE%
        echo [提醒] 請記得編輯 %SECRETS_FILE% 填入正確的帳號密碼！
        echo ---------------------------------------------------
        type "%SECRETS_FILE%"
        echo ---------------------------------------------------
        echo.
        set /p "CONTINUE=按 Enter 繼續，或關閉視窗去編輯檔案..."
    ) else (
        echo [錯誤] 找不到 config\secrets.yaml.example，請手動建立 %SECRETS_FILE%
        pause
        exit /b 1
    )
)

:: --------------------------------------------
:: 6. 設定 CSV 檔案參數
:: --------------------------------------------
set CSV_ARG=
set EXTRA_ARGS=

if "%~1"=="" (
    echo.
    echo [提示] 未指定 CSV 檔案，使用預設值: data\prompts_example.csv
    set CSV_ARG=--csv data\prompts_example.csv
) else (
    if exist "%~1" (
        set CSV_ARG=--csv %~1
        shift
    ) else (
        :: 檢查是否已包含 --csv 參數
        echo %* | findstr /i "\-\-csv" >nul 2>&1
        if %errorlevel% equ 0 (
            set CSV_ARG=
        ) else (
            echo [提示] 未指定 CSV 檔案，使用預設值: data\prompts_example.csv
            set CSV_ARG=--csv data\prompts_example.csv
        )
    )
)

:: 收集剩餘參數
set EXTRA_ARGS=
:collect_args
if "%~1"=="" goto done_args
set EXTRA_ARGS=!EXTRA_ARGS! %1
shift
goto collect_args
:done_args

:: --------------------------------------------
:: 7. 啟動執行
:: --------------------------------------------
echo.
echo ====================================================
echo   Joule Auto Test 啟動中...
echo ====================================================
echo.

uv run python -m joule_auto_test.main %CSV_ARG% %EXTRA_ARGS%

echo.
echo ====================================================
echo   執行完成
echo ====================================================
pause
