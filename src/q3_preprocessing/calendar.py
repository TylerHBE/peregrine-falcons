"""ISO-week calendar matching Tyler: ISO year and sin/cos(2*pi*week/53)."""
import numpy as np
import pandas as pd

CALENDAR_COLUMNS=('iso_year','week_sin','week_cos')


def calendar_array(week_starts):
    dates=pd.DatetimeIndex(pd.to_datetime(list(week_starts),errors='raise'))
    if dates.hasnans or np.any(dates.weekday!=0):raise ValueError('Calendar keys must be valid Monday week starts')
    iso=dates.isocalendar();year=iso.year.to_numpy(dtype=np.float64);week=iso.week.to_numpy(dtype=np.float64)
    phase=2*np.pi*week/53
    return np.column_stack((year,np.sin(phase),np.cos(phase))).astype(np.float32)
