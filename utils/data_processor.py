import math
import warnings
import pandas as pd


def _safe_round(value, decimals: int = 2):
    """Convert numpy/pandas scalar to JSON-safe rounded float, or None if NaN/Inf."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(num) or math.isinf(num):
        return None
    return round(num, decimals)


def analyze_dataframe(df: pd.DataFrame) -> dict:
    """
    Analyze a DataFrame and return a JSON-serializable summary dict.
    This compact 'data context' is sent to the LLM instead of raw rows.
    """
    rows, cols = df.shape
    dtypes = {str(k): str(v) for k, v in df.dtypes.items()}
    nulls = {str(k): int(v) for k, v in df.isnull().sum().items() if int(v) > 0}

    numeric_cols = [str(c) for c in df.select_dtypes(include="number").columns]
    object_cols = [str(c) for c in df.select_dtypes(include=["object", "category", "bool", "string"]).columns]

    date_cols = []
    for col in df.columns:
        col_str = str(col)
        col_lower = col_str.lower()
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            date_cols.append(col_str)
        elif "date" in col_lower or "time" in col_lower:
            date_cols.append(col_str)
        elif col_str in object_cols:
            sample = df[col].dropna().head(10)
            if len(sample) > 0:
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", UserWarning)
                        pd.to_datetime(sample, errors="raise")
                    date_cols.append(col_str)
                except (ValueError, TypeError):
                    pass

    for d_col in date_cols:
        if d_col in object_cols:
            object_cols.remove(d_col)
        if d_col in numeric_cols:
            numeric_cols.remove(d_col)

    stats = {
        "summary": {
            "total_rows": int(rows),
            "total_columns": int(cols),
            "columns": [str(c) for c in df.columns],
            "dtypes": dtypes,
            "numeric_columns": numeric_cols,
            "categorical_columns": object_cols,
            "temporal_columns": date_cols,
        },
        "null_counts": nulls,
        "numeric_summary": {},
        "categorical_summary": {},
        "temporal_summary": {},
    }

    for col in numeric_cols:
        col_lower = col.lower()
        if any(token in col_lower for token in ["id", "zip", "code", "postal"]):
            stats["numeric_summary"][col] = {
                "type": "indicator_or_id",
                "unique_values": int(df[col].nunique()),
            }
            continue

        non_null = df[col].dropna()
        if non_null.empty:
            stats["numeric_summary"][col] = {"note": "All values are null"}
            continue

        desc = non_null.describe()
        entry = {
            "mean": _safe_round(desc.get("mean")),
            "min": _safe_round(desc.get("min")),
            "max": _safe_round(desc.get("max")),
            "std": _safe_round(desc.get("std")),
            "median": _safe_round(desc.get("50%")),
        }
        if any(k in col_lower for k in ["price", "sales", "profit", "revenue", "amount", "cost"]):
            entry["sum"] = _safe_round(non_null.sum())

        stats["numeric_summary"][col] = {k: v for k, v in entry.items() if v is not None}

    for col in object_cols:
        unique_count = int(df[col].nunique())
        if unique_count > 100:
            stats["categorical_summary"][col] = {
                "unique_values_count": unique_count,
                "note": "High cardinality column (e.g., ID or Name)",
                "sample_values": [str(v) for v in df[col].dropna().head(3).tolist()],
            }
        else:
            value_counts = df[col].value_counts().head(3)
            total_non_null = int(df[col].notnull().sum())
            top_values = {}
            for val, count in value_counts.items():
                pct = round((int(count) / total_non_null) * 100, 1) if total_non_null > 0 else 0.0
                top_values[str(val)] = f"{int(count)} ({pct}%)"

            stats["categorical_summary"][col] = {
                "unique_values_count": unique_count,
                "top_values": top_values,
            }

    for col in date_cols:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                non_null_dates = pd.to_datetime(df[col], errors="coerce").dropna()
            if not non_null_dates.empty:
                stats["temporal_summary"][col] = {
                    "start_date": non_null_dates.min().strftime("%Y-%m-%d"),
                    "end_date": non_null_dates.max().strftime("%Y-%m-%d"),
                    "unique_dates": int(non_null_dates.nunique()),
                }
        except Exception as e:
            stats["temporal_summary"][col] = {"error": f"Could not parse dates: {e}"}

    return stats
