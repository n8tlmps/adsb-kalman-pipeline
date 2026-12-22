import numpy as np

EARTH_R = 6_371_000  # Earth radius in meters


def to_xy(lat, lon, lat0, lon0):
    """Convert lat/lon (degrees) to x/y in meters around a reference point."""
    x = np.radians(lon - lon0) * EARTH_R * np.cos(np.radians(lat0))
    y = np.radians(lat - lat0) * EARTH_R
    return x, y


def to_latlon(x, y, lat0, lon0):
    """Convert x/y in meters back to lat/lon."""
    lat = lat0 + np.degrees(y / EARTH_R)
    lon = lon0 + np.degrees(x / (EARTH_R * np.cos(np.radians(lat0))))
    return lat, lon


def kalman_cv(t, x_meas, y_meas, sigma_pos=50.0, sigma_acc=3.0):
    """
    Constant-velocity Kalman filter.
    State: [x, y, vx, vy] in meters and meters/second.
    t: timestamps in seconds (can be unevenly spaced).
    """
    n = len(t)
    H = np.array([[1, 0, 0, 0],
                  [0, 1, 0, 0]], dtype=float)   # we only measure position
    R = np.eye(2) * sigma_pos**2                # measurement noise

    s = np.array([x_meas[0], y_meas[0], 0.0, 0.0])
    P = np.diag([sigma_pos**2, sigma_pos**2, 100.0**2, 100.0**2])

    out = np.zeros((n, 4))
    out[0] = s

    for k in range(1, n):
        dt = t[k] - t[k - 1]

        F = np.array([[1, 0, dt, 0],
                      [0, 1, 0, dt],
                      [0, 0, 1,  0],
                      [0, 0, 0,  1]], dtype=float)

        # process noise from random acceleration
        Q = sigma_acc**2 * np.array([[dt**4/4, 0,       dt**3/2, 0],
                                     [0,       dt**4/4, 0,       dt**3/2],
                                     [dt**3/2, 0,       dt**2,   0],
                                     [0,       dt**3/2, 0,       dt**2]])

        # predict
        s = F @ s
        P = F @ P @ F.T + Q

        # update
        z = np.array([x_meas[k], y_meas[k]])
        S = H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)
        s = s + K @ (z - H @ s)
        P = (np.eye(4) - K @ H) @ P

        out[k] = s

    return out