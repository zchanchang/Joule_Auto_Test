# Joule Auto Test 🤖

網頁自動化測試工具 — 自動登入 → 開啟 Joule 聊天視窗 → 批次輸入 Prompt → 截圖 → 產生 Excel 報告。

## 安裝

```bash
# 確認已安裝 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 安裝依賴
cd Joule_Auto_Test
uv sync
```

**前置需求：** 需要安裝 [Google Chrome](https://www.google.com/chrome/) 瀏覽器，ChromeDriver 會由程式自動下載。

## 使用方式

### 1. 編輯機密設定檔

專案中已經提供了 `config/secrets.yaml.example`，請將其複製為 `config/secrets.yaml` 並填入實際資料：

```bash
cp config/secrets.yaml.example config/secrets.yaml
# 使用編輯器填入 URL、帳號、密碼
```

`config/secrets.yaml` 內容範例：

```yaml
LOGIN_URL: "https://your-joule-url.com"

# 主頁面登入
MAIN_USERNAME: "your-main-username"
MAIN_PASSWORD: "your-main-password"

# Joule 頁面登入
JOULE_USERNAME: "your-joule-username"
JOULE_PASSWORD: "your-joule-password"
```

> [!NOTE]
> `config/secrets.yaml` 已被加入 `.gitignore`，不會上傳到版本控制系統。

### 2. 編輯動作設定檔

修改 `config/actions.yaml`，填入各個 HTML 元素的 ID / CSS Selector / XPath。
`actions.yaml` 中會使用 `secrets.yaml` 的變數，例如：
- 主頁面登入：使用了 `${MAIN_USERNAME}`, `${MAIN_PASSWORD}`
- Joule 登入：使用了 `${JOULE_USERNAME}`, `${JOULE_PASSWORD}`

### 3. 準備 Prompt CSV

建立 CSV 檔案，每行一個 prompt：

```csv
prompt
What is SAP S/4HANA?
How to create a purchase order?
```

### 4. 執行

```bash
uv run python -m joule_auto_test.main --csv data/prompts_example.csv
```

#### 完整參數

| 參數 | 說明 | 預設值 |
|------|------|--------|
| `--config` | YAML 設定檔路徑 | `config/actions.yaml` |
| `--csv` | Prompt CSV 檔案路徑 | **必填** |
| `--output` | 輸出目錄 | `output/` |
| `--image-height` | Excel 截圖顯示高度 (px) | `400` |

### 5. 查看結果

- 截圖：`output/screenshots/<timestamp>/`
- Excel 報告：`output/reports/joule_test_report_<timestamp>.xlsx`

## 設定檔說明

`config/actions.yaml` 控制所有網頁操作，完全不需要改程式碼：

### 支援的動作類型

| 動作 | 說明 |
|------|------|
| `input` | 輸入文字 |
| `click` | 點擊元素 |
| `switch_to_iframe` | 切換到 iframe |
| `switch_to_default` | 切回主頁面 |
| `wait_visible` | 等待元素出現 |
| `wait` | 單純等待 |

### 支援的元素定位方式

每個動作可用以下三種方式擇一定位元素：

| 方式 | 範例 |
|------|------|
| `element_id` | `"loginButton"` |
| `css_selector` | `"button.submit-btn"` |
| `xpath` | `"//button[@type='submit']"` |

### 環境變數替換

設定檔中的 `${ENV_VAR}` 會在執行時替換為對應的環境變數值，避免帳密寫死在檔案中。

## 專案結構

```
Joule_Auto_Test/
├── config/actions.yaml           # 網頁動作設定檔
├── data/prompts_example.csv      # 範例 prompt
├── output/                       # 執行產出
│   ├── screenshots/              # 截圖
│   └── reports/                  # Excel 報告
└── src/joule_auto_test/
    ├── main.py                   # 主程式入口
    ├── config_loader.py          # 設定檔載入
    ├── web_driver.py             # 瀏覽器管理
    ├── actions.py                # 動作執行引擎
    ├── csv_reader.py             # CSV 讀取
    └── report_generator.py       # Excel 報告產生
```
