from language import tr, preferences
"""One private training worker. The owner commits the adapter before enabling reuse."""
import atexit
import json
import os
import queue
import subprocess
import threading
from pathlib import Path


def signature(folder):
    if not folder.is_dir():
        return ()
    return tuple(sorted((f.name, f.stat().st_size, f.stat().st_mtime_ns)
                        for f in folder.iterdir() if f.is_file()))


class Worker:
    def __init__(self):
        self.process = self.key = self.timer = None
        self.lock = threading.RLock()
        self.generation = 0

    def release(self, token=None):
        with self.lock:
            if token is not None and token != self.generation:
                return
            if self.timer:
                self.timer.cancel()
                self.timer = None
            proc, self.process, self.key = self.process, None, None
            if proc:
                try:
                    proc.stdin.close()
                except OSError:
                    pass
                if proc.poll() is None:
                    try:
                        proc.wait(timeout=0.7)
                    except subprocess.TimeoutExpired:
                        import app
                        app.stop_process_tree(proc)
                        proc.wait(timeout=10)

    def committed(self, adapter):
        with self.lock:
            self.adapter_stamp = signature(adapter)
            self.timer = threading.Timer(300, self.release, (self.generation,))
            self.timer.daemon = True
            self.timer.start()

    @staticmethod
    def read_pipe(proc, messages):
        with proc.stdout:
            for line in proc.stdout:
                messages.put(line)
        messages.put(None)

    def run(self, command, log, rows):
        import app
        from train_lora import small_job
        args = dict(zip(command[3::2], command[4::2]))
        base, adapter = Path(args['--base']), Path(args['--adapter'])
        key = (command[0], base, signature(base), adapter, args['--engine'],
               small_job(base, args['--engine'], rows))
        with self.lock:
            self.generation += 1
            if self.timer:
                self.timer.cancel()
            if (not self.process or self.process.poll() is not None or self.key != key
                    or self.adapter_stamp != signature(adapter)):
                self.release()
                self.messages = queue.Queue()
                self.process = subprocess.Popen([*command[:3], '--worker'], cwd=app.ROOT,
                        env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUNBUFFERED='1'),
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        encoding='utf-8', errors='replace', creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                self.key = key
                threading.Thread(target=self.read_pipe, args=(self.process, self.messages), daemon=True).start()
            self.process.stdin.write(json.dumps(command[3:]) + '\n')
            self.process.stdin.flush()
        with log.open('a', encoding='utf-8') as stream:
            while True:
                app.check_cancel()
                try:
                    line = self.messages.get(timeout=.12)
                except queue.Empty:
                    continue
                if line is None:
                    raise RuntimeError("학습 프로세스 종료\n" + app.log_tail(log, 2200))
                if line.startswith('MSS_STEP '):
                    phase, done, total = json.loads(line[9:])
                    app.meter(phase, done, total, reset=done == 0)
                elif line.strip() == 'MSS_COMMIT':
                    return
                else:
                    stream.write(line)
                    stream.flush()
                    if line.strip() and '%' not in line:
                        app.jobs['detail'] = line.strip()[:120]


worker = Worker()
atexit.register(worker.release)
