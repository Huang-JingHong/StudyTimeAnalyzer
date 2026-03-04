"""
学时达标计算器 - 核心计算逻辑
"""
import calendar
from datetime import date
from typing import Optional, Tuple

MONTHLY_HOURS = 1.5
LAST_MONTH_HOURS = 2.5
POLICY_START_DATE = date(2026, 1, 1)


def count_months_ceil(start_date: date, end_date: date) -> int:
    """
    计算从 start_date 到 end_date 的月数（向上取整）。
    一个月定义为：某月某日至下月同日。
    对于无法对应的日期取当月最后一天（如1月31日→2月28日）。
    """
    if end_date <= start_date:
        return 0

    anchor_day = start_date.day
    raw_months = (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month)

    max_day_in_end_month = calendar.monthrange(end_date.year, end_date.month)[1]
    anniversary_day = min(anchor_day, max_day_in_end_month)

    if end_date.day < anniversary_day:
        # 未到本月的"周年日"，完整月数 = raw_months - 1，但有剩余天数需向上取整
        return raw_months
    elif end_date.day == anniversary_day:
        return raw_months
    else:
        # 超过了本月的"周年日"，多出的天数向上取整为1个月
        return raw_months + 1


def calculate_required_hours(months: int, is_resigned: bool) -> float:
    """根据月数和是否离职计算所需学时。"""
    if months <= 0:
        return 0.0

    if is_resigned:
        if months == 1:
            return LAST_MONTH_HOURS
        return (months - 1) * MONTHLY_HOURS + LAST_MONTH_HOURS
    else:
        return months * MONTHLY_HOURS


def evaluate_employee(
    join_date: date,
    resign_date: Optional[date],
    is_employed: bool,
    training_hours: float,
    query_date: date,
) -> Tuple[float, int, str]:
    """
    评估单个员工学时是否达标。

    Returns:
        (所需学时, 计算月数, 达标情况)
        达标情况: "通过" / "未通过" / "不适用"
    """
    is_resigned = not is_employed

    effective_join = max(join_date, POLICY_START_DATE)

    if is_resigned:
        if resign_date is None:
            return 0.0, 0, "不适用"
        if resign_date < effective_join:
            return 0.0, 0, "不适用"
        end_date = resign_date
    else:
        end_date = query_date

    if end_date < effective_join:
        return 0.0, 0, "不适用"

    months = count_months_ceil(effective_join, end_date)
    required = calculate_required_hours(months, is_resigned)

    if training_hours >= required:
        status = "通过"
    else:
        status = "未通过"

    return required, months, status
