"""One bounded raster worker, isolated from the interactive Python/SDL thread."""
import multiprocessing as mp
import queue
from detail import build_patches

def worker(requests,results):
    while True:
        request=requests.get()
        if request is None: return
        try:
            results.put((True,build_patches(*request)))
        except Exception as exc:
            results.put((False,f'{type(exc).__name__}: {exc}'))

class DetailJob:
    def __init__(self,pool):
        self.pool=pool
        self.response=None

    def done(self):
        if self.response is None:
            try: self.response=self.pool.results.get_nowait()
            except queue.Empty:
                if not self.pool.process.is_alive():
                    self.response=(False,'SVG detail worker stopped unexpectedly')
        return self.response is not None

    def result(self):
        if not self.done(): raise RuntimeError('Detail result is not ready')
        success,value=self.response
        if not success: raise RuntimeError(value)
        return value

class DetailPool:
    def __init__(self):
        context=mp.get_context('spawn')
        self.requests=context.Queue(maxsize=1)
        self.results=context.Queue(maxsize=1)
        self.process=context.Process(target=worker,args=(self.requests,self.results),daemon=True)
        self.process.start()

    def submit(self,project,centers,requests):
        if not self.process.is_alive(): raise RuntimeError('SVG detail worker is unavailable')
        self.requests.put((project,centers,requests))
        return DetailJob(self)

    def shutdown(self):
        # No source files are modified by this worker; unfinished patches may be discarded.
        if self.process.is_alive():
            self.process.terminate()
        self.process.join(timeout=3)
        if self.process.is_alive():
            self.process.kill(); self.process.join()
        self.requests.close(); self.results.close()
        self.requests.cancel_join_thread(); self.results.cancel_join_thread()
