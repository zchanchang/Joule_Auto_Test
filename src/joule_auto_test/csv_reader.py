"""CSV 讀取器 - 從 CSV 檔案讀取 prompt 清單"""

import csv
from pathlib import Path


def read_prompts(csv_path: str | Path) -> list[str]:
    """
    讀取 CSV 檔案中的 prompt 清單

    CSV 格式支援：
    - 單欄位：每行一個 prompt
    - 有標題列：首行為 'prompt' 標題會自動跳過
    - 支援 UTF-8 BOM 編碼

    Args:
        csv_path: CSV 檔案路徑

    Returns:
        prompt 字串清單
    """
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV 檔案不存在: {csv_path}")

    prompts: list[str] = []

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.reader(f)

        for i, row in enumerate(reader):
            if not row:
                continue

            value = row[0].strip()

            # 跳過標題列（不區分大小寫）
            if i == 0 and value.lower() in ("prompt", "prompts", "question", "問題"):
                continue

            if value:
                prompts.append(value)

    if not prompts:
        raise ValueError(f"CSV 檔案中沒有找到任何 prompt: {csv_path}")

    print(f"📋 已讀取 {len(prompts)} 個 prompt")
    return prompts
