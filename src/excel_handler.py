"""
学时达标计算器 - Excel 读写与数据处理
"""
import os
from datetime import date, datetime
from typing import Optional, Callable, Tuple, Dict

import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from calculator import evaluate_employee

PASS_FILL = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
FAIL_FILL = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
NA_FILL = PatternFill(start_color="FFFFCC", end_color="FFFFCC", fill_type="solid")

HEADER_FILL = PatternFill(start_color="4285F4", end_color="4285F4", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF", name="Microsoft YaHei", size=10)
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center")
THIN_BORDER = Border(
    left=Side(style="thin", color="DADCE0"),
    right=Side(style="thin", color="DADCE0"),
    top=Side(style="thin", color="DADCE0"),
    bottom=Side(style="thin", color="DADCE0"),
)

KEY_COLUMNS = ["是否在职", "入职时间", "离职时间", "培训总时长"]


def parse_date(value) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue
    return None


def parse_float(value) -> float:
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return 0.0
    return 0.0


def _match_key(header_name: str) -> Optional[str]:
    """将实际表头名称匹配到标准关键列名。支持前缀匹配，如 '培训总时长(小时)' → '培训总时长'。"""
    for key in KEY_COLUMNS:
        if header_name == key or header_name.startswith(key):
            return key
    return None


def find_header_row(ws) -> Tuple[int, Dict[str, int]]:
    """查找表头行并返回 (行号, {标准列名: 列号}) 映射。使用前缀匹配兼容不同表头格式。"""
    for row in ws.iter_rows(min_row=1, max_row=min(20, ws.max_row or 1)):
        col_map = {}
        row_num = None
        for cell in row:
            if cell.value is not None:
                row_num = cell.row
                name = str(cell.value).strip()
                matched_key = _match_key(name)
                if matched_key:
                    col_map[matched_key] = cell.column
                else:
                    col_map[name] = cell.column
        if row_num and sum(1 for k in KEY_COLUMNS if k in col_map) >= 3:
            return row_num, col_map
    raise ValueError("无法在前20行中找到有效表头，请确认Excel文件包含必要的列（是否在职、入职时间、离职时间、培训总时长）")


def process_workbook(
    file_path: str,
    query_date: date,
    progress_callback: Optional[Callable[[int], None]] = None,
) -> Tuple[openpyxl.Workbook, Dict[str, int]]:
    """
    处理 Excel 文件：读取、计算、添加结果列和行颜色。
    返回处理后的 Workbook 和统计摘要。
    """
    wb = openpyxl.load_workbook(file_path)
    ws = wb.active

    header_row, col_map = find_header_row(ws)

    join_col = col_map.get("入职时间")
    resign_col = col_map.get("离职时间")
    status_col = col_map.get("是否在职")
    training_col = col_map.get("培训总时长")

    if not all([join_col, status_col, training_col]):
        raise ValueError("缺少必要列：入职时间、是否在职、培训总时长")

    new_col_required = ws.max_column + 1
    new_col_months = new_col_required + 1
    new_col_result = new_col_months + 1

    headers_to_add = [
        (new_col_required, "所需学时"),
        (new_col_months, "计算月数"),
        (new_col_result, "达标情况"),
    ]
    for col_idx, title in headers_to_add:
        cell = ws.cell(row=header_row, column=col_idx, value=title)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGNMENT
        cell.border = THIN_BORDER

    summary = {"通过": 0, "未通过": 0, "不适用": 0, "总计": 0}
    total_data_rows = ws.max_row - header_row
    if total_data_rows <= 0:
        return wb, summary

    for i, row_idx in enumerate(range(header_row + 1, ws.max_row + 1)):
        first_cell_val = ws.cell(row=row_idx, column=1).value
        status_val = ws.cell(row=row_idx, column=status_col).value if status_col else None
        if first_cell_val is None and status_val is None:
            continue

        join_date = parse_date(ws.cell(row=row_idx, column=join_col).value) if join_col else None
        resign_date = parse_date(ws.cell(row=row_idx, column=resign_col).value) if resign_col else None
        is_employed_raw = ws.cell(row=row_idx, column=status_col).value if status_col else None
        training_hours = parse_float(ws.cell(row=row_idx, column=training_col).value) if training_col else 0.0

        is_employed = str(is_employed_raw).strip() == "是" if is_employed_raw is not None else True

        if join_date is None:
            required, months, result = 0.0, 0, "不适用"
        else:
            required, months, result = evaluate_employee(
                join_date, resign_date, is_employed, training_hours, query_date
            )

        ws.cell(row=row_idx, column=new_col_required, value=round(required, 2))
        ws.cell(row=row_idx, column=new_col_months, value=months)
        ws.cell(row=row_idx, column=new_col_result, value=result)

        if result == "通过":
            fill = PASS_FILL
        elif result == "未通过":
            fill = FAIL_FILL
        else:
            fill = NA_FILL

        for col in range(1, new_col_result + 1):
            cell = ws.cell(row=row_idx, column=col)
            cell.fill = fill
            cell.border = THIN_BORDER

        for c in (new_col_required, new_col_months, new_col_result):
            ws.cell(row=row_idx, column=c).alignment = Alignment(horizontal="center")

        summary["总计"] += 1
        summary[result] = summary.get(result, 0) + 1

        if progress_callback and total_data_rows > 0:
            progress_callback(int((i + 1) / total_data_rows * 100))

    for col_idx, _ in headers_to_add:
        letter = get_column_letter(col_idx)
        ws.column_dimensions[letter].width = 14

    return wb, summary


def save_workbook(wb: openpyxl.Workbook, output_path: str) -> None:
    wb.save(output_path)
