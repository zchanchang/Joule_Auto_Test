#!/bin/bash

# Joule Auto Test 啟動腳本
# 用法: ./run.sh [prompt_csv_file] [其他參數...]

# 顏色定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 檢查 uv 是否安裝
if ! command -v uv &> /dev/null; then
    echo -e "${RED}錯誤: 未安裝 uv。請先執行以下指令安裝:${NC}"
    echo "curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# 檢查 secrets.yaml 是否存在
SECRETS_FILE="config/secrets.yaml"
if [ ! -f "$SECRETS_FILE" ]; then
    echo -e "${YELLOW}警告: 找不到 $SECRETS_FILE${NC}"
    echo "正在從範例檔案建立..."
    cp config/secrets.yaml.example "$SECRETS_FILE"
    echo -e "${GREEN}✅ 已建立 $SECRETS_FILE${NC}"
    echo -e "${YELLOW}請記得編輯 $SECRETS_FILE 填入正確的帳號密碼！${NC}"
    echo "---------------------------------------------------"
    # 不中斷，但提醒使用者
    cat "$SECRETS_FILE"
    echo "---------------------------------------------------"
    read -p "按 Enter繼續，或 Ctrl+C 離開去編輯檔案..."
fi

# 預設參數
CSV_FILE=${1:-"data/prompts_example.csv"}

# 如果第一個參數是檔案，則視為 CSV，否則視為參數傳遞
if [[ -f "$CSV_FILE" ]]; then
    # 移除第一個參數，保留剩下的
    shift
    CSV_ARG="--csv $CSV_FILE"
else
    # 沒有提供 CSV 檔案，檢查是否直接傳遞了 --csv
    if [[ "$*" != *"--csv"* ]]; then
        echo -e "${YELLOW}提示: 未指定 CSV 檔案，使用預設值: data/prompts_example.csv${NC}"
        CSV_ARG="--csv data/prompts_example.csv"
    else
        CSV_ARG=""
    fi
fi

echo -e "${GREEN}🚀 啟動 Joule Auto Test...${NC}"
echo "---------------------------------------------------"

# 執行
uv run python -m joule_auto_test.main $CSV_ARG "$@"
