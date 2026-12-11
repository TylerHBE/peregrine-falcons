import numpy as np
import pandas as pd


def _iso_week_periods(frame: pd.DataFrame) -> pd.PeriodIndex:
    years = pd.to_numeric(frame["year"], errors="raise").astype(int).astype(str)
    weeks = (
        pd.to_numeric(frame["week"], errors="raise")
        .astype(int)
        .astype(str)
        .str.zfill(2)
    )
    starts = pd.to_datetime(
        years + "-W" + weeks + "-1",
        format="%G-W%V-%u",
        errors="raise",
    )
    return pd.PeriodIndex(starts, freq="W-SUN")


def previous_calendar_month_predictions(
    weekly_maps: pd.DataFrame,
    target_metadata: pd.DataFrame,
    heatmap_columns: list[str],
) -> np.ndarray:
    """Copy the latest weekly map from the month before each target week's Thursday."""
    required = {"year", "week"}
    if not required.issubset(weekly_maps.columns) or not required.issubset(
        target_metadata.columns
    ):
        raise ValueError("Weekly maps and target metadata must include year and week.")
    if not heatmap_columns:
        raise ValueError("At least one heatmap column is required.")
    missing_columns = set(heatmap_columns).difference(weekly_maps.columns)
    if missing_columns:
        raise ValueError(
            f"Weekly maps are missing heatmap columns: {sorted(missing_columns)}"
        )
    if target_metadata.empty:
        raise ValueError("At least one target week is required.")

    source_weeks = _iso_week_periods(weekly_maps)
    if source_weeks.has_duplicates:
        raise ValueError("Weekly maps must contain one row per ISO week.")
    source_months = (
        source_weeks.start_time + pd.Timedelta(days=3)
    ).to_period("M")
    source_values = weekly_maps[heatmap_columns].apply(
        pd.to_numeric, errors="raise"
    ).to_numpy(dtype=np.float32)
    if not np.isfinite(source_values).all():
        raise ValueError("Weekly heatmaps must contain only finite counts.")

    latest_by_month: dict[pd.Period, tuple[pd.Period, np.ndarray]] = {}
    for week, month, values in zip(source_weeks, source_months, source_values):
        current = latest_by_month.get(month)
        if current is None or week > current[0]:
            latest_by_month[month] = (week, values)

    target_weeks = _iso_week_periods(target_metadata)
    predictions = []
    missing_months = []
    for target_week in target_weeks:
        target_month = (
            target_week.start_time + pd.Timedelta(days=3)
        ).to_period("M")
        source_month = target_month - 1
        source = latest_by_month.get(source_month)
        if source is None:
            missing_months.append(str(source_month))
        else:
            predictions.append(source[1])

    if missing_months:
        raise ValueError(
            "No weekly map exists in the previous calendar month for target "
            f"week(s); missing month(s): {', '.join(sorted(set(missing_months)))}."
        )
    return np.stack(predictions).astype(np.float32, copy=False)
