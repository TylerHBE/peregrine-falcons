"""Global 2-degree geometry and Tyler-compatible x-major output positions."""
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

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


def overlap_weights(centers, *, latitude):
    """Separable spherical-area overlap of source footprints with target cells.

    Source centers must be monotonic latitude, or a complete regular longitude
    cycle (any orientation/origin). Latitude endpoint footprints clip at poles.
    Rows sum to one; columns remain in original source order.
    """
    centers = np.asarray(centers, dtype=float)
    order = np.argsort(centers if latitude else (centers + 180) % 360 - 180)
    c = centers[order] if latitude else (centers[order] + 180) % 360 - 180
    if len(c) < 2 or np.any(np.diff(c) <= 0):
        raise ValueError('Distinct coordinate centers required')
    edges = np.r_[c[0]-(c[1]-c[0])/2, (c[:-1]+c[1:])/2,
                  c[-1]+(c[-1]-c[-2])/2]
    if latitude:
        edges = np.clip(edges, -90, 90)
        target = np.arange(-90, 92, 2)
        measure = lambda v: np.sin(np.deg2rad(v))
        shifts = (0,)
    else:
        if not np.allclose(np.diff(c), np.diff(c)[0]) or not np.isclose(np.diff(c)[0]*len(c), 360):
            raise ValueError('A complete regular longitude cycle is required')
        target = np.arange(-180, 182, 2)
        measure = lambda v: v
        shifts = (-360, 0, 360)
    weights = np.zeros((len(target)-1, len(c)))
    for shift in shifts:
        lower = np.maximum(target[:-1, None], edges[None, :-1] + shift)
        upper = np.minimum(target[1:, None], edges[None, 1:] + shift)
        weights += np.where(upper > lower, measure(upper)-measure(lower), 0)
    expected = measure(target[1:])-measure(target[:-1])
    if not np.allclose(weights.sum(axis=1), expected, rtol=1e-7, atol=1e-9):
        raise ValueError('Source footprints do not cover the global target grid')
    weights /= expected[:, None]
    original_order = np.empty_like(weights)
    original_order[:, order] = weights
    return csr_matrix(original_order)


def regrid(maps, lat_weights, lon_weights):
    """Area means, preserving constants and global area-weighted means."""
    a = np.asarray(maps)
    if not np.isfinite(a).all():
        raise ValueError('Missing environmental cells require an explicit missing-data policy')
    result = np.empty((len(a), HEIGHT, WIDTH), dtype=np.float32)
    for i, field in enumerate(a):
        result[i] = lon_weights.dot(lat_weights.dot(field).T).T
    return result
