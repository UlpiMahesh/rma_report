from threading import RLock
from typing import Optional
import pandas as pd

class DataManager:
    def __init__(self):
        self._lock = RLock()
        self._active: Optional[pd.DataFrame] = None
        self._pending: Optional[pd.DataFrame] = None
        self._active_meta = None
        self._pending_meta = None
        self._pending_raw = None
        self._active_raw = None

    def set_pending(self, df, meta, raw=None):
        with self._lock:
            self._pending = df.copy(deep=True)
            self._pending_meta = dict(meta)
            self._pending_raw = raw

    def publish(self):
        with self._lock:
            if self._pending is None:
                raise ValueError("There is no validated upload awaiting publication.")
            self._active = self._pending
            self._active_meta = self._pending_meta
            self._active_raw = self._pending_raw
            self._pending = None
            self._pending_meta = None
            self._pending_raw = None
            return dict(self._active_meta)

    def load_active(self, df, meta, raw=None):
        with self._lock:
            self._active = df
            self._active_meta = dict(meta)
            self._active_raw = raw

    def active_raw(self):
        with self._lock:
            return self._active_raw

    def active(self):
        with self._lock:
            return self._active.copy(deep=True) if self._active is not None else None

    def pending(self):
        with self._lock:
            return self._pending.copy(deep=True) if self._pending is not None else None

    def meta(self, pending=False):
        with self._lock:
            value = self._pending_meta if pending else self._active_meta
            return dict(value) if value else None

    def is_ready(self):
        with self._lock:
            return self._active is not None

store = DataManager()
