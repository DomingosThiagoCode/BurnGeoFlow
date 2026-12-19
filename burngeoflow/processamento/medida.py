"""Área elipsoidal para segmentos lineares no plano longitude/latitude."""

import numpy as np
import shapely as s


def area(g):
    m = np.atleast_1d(g)
    p, idx = s.get_parts(m, return_index=True)
    while np.isin(s.get_type_id(p), [6, 7]).any():
        p, j = s.get_parts(p, return_index=True)
        idx = idx[j]
    rings, ip = s.get_rings(p, return_index=True)
    xy, ir = s.get_coordinates(rings, return_index=True)
    out = np.zeros(len(m))
    if len(ir):
        x, y = np.radians(xy).T
        e = np.sqrt(0.0066943799901413165)

        def prim(lat):
            u = np.sin(lat)
            return (1 - e * e) * 0.5 * (u / (1 - (e * u) ** 2) + np.arctanh(e * u) / e)

        # Simpson por aresta. Subtrair constante por anel reduz cancelamento.
        h = prim(y)
        ref = h[np.r_[0, np.flatnonzero(np.diff(ir)) + 1]]
        w = (
            np.diff(x)
            * (np.diff(ir) == 0)
            * ((h[:-1] + h[1:] + 4 * prim((y[:-1] + y[1:]) / 2)) / 6 - ref[ir[:-1]])
        )
        val = (
            np.abs(np.bincount(ir[:-1], weights=w, minlength=len(rings))) * 6378.137**2
        )
        sign = np.where(np.r_[True, np.diff(ip) != 0], 1, -1)
        np.add.at(out, idx[ip], sign * val)
    return out if np.ndim(g) else out[0]
