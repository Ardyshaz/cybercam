"""Low-overhead rolling pipeline profiler."""
from __future__ import annotations
from collections import defaultdict,deque
from contextlib import contextmanager
import time

class PipelineProfiler:
    def __init__(self,window=120,enabled=True):self.enabled=enabled;self.samples=defaultdict(lambda:deque(maxlen=window))
    @contextmanager
    def stage(self,name):
        if not self.enabled:yield;return
        start=time.perf_counter()
        try:yield
        finally:self.samples[name].append((time.perf_counter()-start)*1000)
    def snapshot(self):
        result={}
        for name,values in self.samples.items():
            ordered=sorted(values);result[name]={"mean_ms":sum(values)/len(values),"p95_ms":ordered[min(len(ordered)-1,int(len(ordered)*.95))]}
        return result
