"""Global 2-degree geometry and Tyler-compatible x-major output positions."""
import numpy as np
import pandas as pd

HEIGHT, WIDTH, CELLS = 90, 180, 16200
CHANNELS = ('previous_birds', 'co2', 'temperature', 'x', 'y')


def flatten_maps(maps):
    a = np.asarray(maps)
    if a.shape[-2:] != (HEIGHT, WIDTH):
        raise ValueError('Expected latitude rows and longitude columns: [...,90,180]')
    return a.swapaxes(-1, -2).reshape(*a.shape[:-2], CELLS)


def restore_maps(flat):
    a = np.asarray(flat)
    if a.shape[-1] != CELLS:
        raise ValueError('Expected 16200 x-major positions')
    return a.reshape(*a.shape[:-1], WIDTH, HEIGHT).swapaxes(-1, -2)


def coordinate_maps():
    return np.meshgrid(np.linspace(-1, 1, WIDTH, dtype=np.float32),
                       np.linspace(-1, 1, HEIGHT, dtype=np.float32))


def lookup():
    x = np.repeat(np.arange(WIDTH), HEIGHT)
    y = np.tile(np.arange(HEIGHT), WIDTH)
    return pd.DataFrame(dict(pos=x * HEIGHT + y, x=x, y=y,
                             longitude=-179 + 2*x, latitude=-89 + 2*y,
                             lon_min=-180 + 2*x, lon_max=-178 + 2*x,
                             lat_min=-90 + 2*y, lat_max=-88 + 2*y))


def cell_indices(lat, lon):
    """Closed poles, +180 wraps to -180; caller must reject out-of-range input."""
    lat, lon = np.asarray(lat), np.asarray(lon)
    if not (np.isfinite(lat).all() and np.isfinite(lon).all()
            and (np.abs(lat) <= 90).all() and (np.abs(lon) <= 180).all()):
        raise ValueError('Invalid geographic coordinates')
    x = np.floor(((lon + 180) % 360) / 2).astype(int)
    y = np.minimum(np.floor((lat + 90) / 2).astype(int), HEIGHT - 1)
    return y, x
