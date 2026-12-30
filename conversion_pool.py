import os
import threading
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait

_worker = threading.local()


def cpu_budget():
    count = getattr(os, "process_cpu_count", os.cpu_count)()
    if hasattr(os, "sched_getaffinity"):
        count = min(count or 1, len(os.sched_getaffinity(0)))
    return max(1, (count or 1) // 2)


def _start_worker():
    _worker.active = True


def configure_encoder(stream):
    threads = 1 if getattr(_worker, "active", False) else cpu_budget()
    codec = stream.codec_context
    codec.thread_count = threads
    if codec.name == "libx265":
        options = dict(codec.options)
        options["x265-params"] = f"pools=none:frame-threads={min(threads, 16)}:wpp=0"
        codec.options = options


class ConversionPool:
    def __init__(self, total, on_result):
        self.limit = min(cpu_budget(), max(1, total))
        self.on_result = on_result
        self.pending = {}
        self.targets = set()
        self.executor = ThreadPoolExecutor(max_workers=self.limit, initializer=_start_worker)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.executor.shutdown(wait=True)
        self.drain()

    def drain(self, one=False):
        if not self.pending:
            return
        done = wait(self.pending, return_when=FIRST_COMPLETED).done if one else list(self.pending)
        for future in done:
            source, key = self.pending.pop(future)
            self.targets.remove(key)
            self.on_result(source, future)

    def submit(self, source, target, function, *args, **kwargs):
        key = str(target.resolve()).casefold() if target is not None else None
        if key in self.targets:
            self.drain()
        if self.limit == 1 or target is None or target.exists():
            self.drain()
            future = Future()
            try:
                future.set_result(function(*args, **kwargs))
            except Exception as error:
                future.set_exception(error)
            self.on_result(source, future)
            return

        future = self.executor.submit(function, *args, **kwargs)
        self.pending[future] = (source, key)
        self.targets.add(key)
        if len(self.pending) >= self.limit:
            self.drain(one=True)
