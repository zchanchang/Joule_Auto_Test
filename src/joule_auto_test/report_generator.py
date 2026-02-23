"""Excel 報告產生器 - 將 prompt 與截圖整合成 Excel 檔"""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XlImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage


# Excel 常數
# 1 point ≈ 0.75 pixel, openpyxl 行高單位為 point
PIXEL_TO_POINT = 0.75
# 欄寬單位比例（大約 7 pixel = 1 字元寬度）
PIXEL_TO_CHAR_WIDTH = 7.0

# 樣式
HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(name="Microsoft JhengHei", size=12, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Microsoft JhengHei", size=11)
BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def generate_report(
    prompts: list[str],
    screenshot_paths: list[Path],
    output_path: str | Path,
    image_height_px: int = 400,
) -> Path:
    """
    產生 Excel 報告

    每行包含：序號、Prompt 內容、對應的截圖
    截圖會等比縮放，高度對齊行高。

    Args:
        prompts: prompt 文字清單
        screenshot_paths: 對應的截圖檔案路徑清單
        output_path: 輸出 Excel 檔案路徑
        image_height_px: 截圖在 Excel 中顯示的高度（pixel）

    Returns:
        實際儲存的 Excel 檔案路徑
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Joule 測試結果"

    # 設定標題列
    headers = ["序號", "Prompt", "結果截圖"]
    col_widths = [8, 60, 100]  # 字元寬度

    for col_idx, (header, width) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # 標題列高度
    ws.row_dimensions[1].height = 30

    # 填入資料
    for i, (prompt, screenshot) in enumerate(zip(prompts, screenshot_paths), 1):
        row_idx = i + 1  # 資料從第 2 行開始

        # 序號
        cell_no = ws.cell(row=row_idx, column=1, value=i)
        cell_no.font = BODY_FONT
        cell_no.alignment = Alignment(horizontal="center", vertical="center")
        cell_no.border = BORDER

        # Prompt 內容
        cell_prompt = ws.cell(row=row_idx, column=2, value=prompt)
        cell_prompt.font = BODY_FONT
        cell_prompt.alignment = Alignment(
            horizontal="left", vertical="center", wrap_text=True
        )
        cell_prompt.border = BORDER

        # 截圖欄位邊框
        cell_img = ws.cell(row=row_idx, column=3, value="")
        cell_img.border = BORDER

        # 插入截圖
        if screenshot.exists():
            # 讀取原始圖片尺寸
            with PILImage.open(screenshot) as pil_img:
                orig_width, orig_height = pil_img.size

            # 計算縮放比例，讓圖片高度 = image_height_px
            scale = image_height_px / orig_height
            new_width = int(orig_width * scale)
            new_height = image_height_px

            # 設定行高（pixel → point）
            ws.row_dimensions[row_idx].height = new_height * PIXEL_TO_POINT

            # 確保截圖欄寬度足夠
            needed_char_width = new_width / PIXEL_TO_CHAR_WIDTH + 2
            if needed_char_width > col_widths[2]:
                ws.column_dimensions[get_column_letter(3)].width = needed_char_width

            # 插入圖片
            xl_img = XlImage(str(screenshot))
            xl_img.width = new_width
            xl_img.height = new_height

            # 定位到該行的第 3 欄
            anchor = f"C{row_idx}"
            ws.add_image(xl_img, anchor)

            print(f"  📊 第 {i} 行: 截圖 {orig_width}x{orig_height} → {new_width}x{new_height}")
        else:
            # 截圖不存在，設定基本行高
            ws.row_dimensions[row_idx].height = 25
            cell_img.value = "（截圖不存在）"
            print(f"  ⚠️  第 {i} 行: 截圖不存在 {screenshot}")

    # 儲存
    wb.save(str(output_path))
    print(f"\n📁 Excel 報告已儲存: {output_path}")

    return output_path
