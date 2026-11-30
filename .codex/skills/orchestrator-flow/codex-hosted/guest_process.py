"""Contain a guest turn and its tool descendants in one Windows job."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
import subprocess
import sys
import time


class Job:
    """Keep the only job handle in the supervisor. Children cannot break away."""

    def __init__(self):
        if os.name != "nt":
            raise OSError("Verified Claude guest process containment is currently available on Windows only")
        api = ctypes.WinDLL("kernel32", use_last_error=True)

        def bind(name, result, *args):
            method = getattr(api, name)
            method.restype = result
            method.argtypes = args
            return method

        create = bind("CreateJobObjectW", wintypes.HANDLE, ctypes.c_void_p, wintypes.LPCWSTR)
        set_info = bind("SetInformationJobObject", wintypes.BOOL, wintypes.HANDLE,
                        ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
        self.query = bind("QueryInformationJobObject", wintypes.BOOL, wintypes.HANDLE,
                          ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p)
        self.assign = bind("AssignProcessToJobObject", wintypes.BOOL, wintypes.HANDLE, wintypes.HANDLE)
        self.open_process = bind("OpenProcess", wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        self.terminate = bind("TerminateJobObject", wintypes.BOOL, wintypes.HANDLE, wintypes.UINT)
        self.close = bind("CloseHandle", wintypes.BOOL, wintypes.HANDLE)
        self.handle = self.check(create(None, None))
        limits = ExtendedLimitInformation()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        try:
            self.check(set_info(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        except OSError:
            self.close(self.handle)
            raise

    @staticmethod
    def check(result):
        if not result:
            raise ctypes.WinError(ctypes.get_last_error())
        return result

    def contain(self, pid):
        process = self.check(self.open_process(0x0101, False, pid))  # PROCESS_SET_QUOTA | PROCESS_TERMINATE
        try:
            self.check(self.assign(self.handle, process))
        finally:
            self.close(process)

    def active(self):
        info = AccountingInformation()
        self.check(self.query(self.handle, 1, ctypes.byref(info), ctypes.sizeof(info), None))
        return info.active

    def stop(self):
        if self.active():
            self.check(self.terminate(self.handle, 1))
        deadline = time.monotonic() + 10
        while self.active():
            if time.monotonic() >= deadline:
                raise OSError("The guest job still has active processes")
            time.sleep(0.05)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close(self.handle)


class BasicLimitInformation(ctypes.Structure):
    _fields_ = [(name, ctypes.c_longlong) for name in ("process_time", "job_time")] + [
        ("flags", wintypes.DWORD), ("minimum_working_set", ctypes.c_size_t),
        ("maximum_working_set", ctypes.c_size_t), ("active_process_limit", wintypes.DWORD),
        ("affinity", ctypes.c_size_t), ("priority_class", wintypes.DWORD),
        ("scheduling_class", wintypes.DWORD),
    ]


class ExtendedLimitInformation(ctypes.Structure):
    _fields_ = [("basic", BasicLimitInformation), ("io_counters", ctypes.c_ulonglong * 6)] + [
        (name, ctypes.c_size_t) for name in ("process_memory", "job_memory", "peak_process", "peak_job")
    ]


class AccountingInformation(ctypes.Structure):
    _fields_ = [("times", ctypes.c_longlong * 4), ("page_faults", wintypes.DWORD),
                ("total", wintypes.DWORD), ("active", wintypes.DWORD), ("terminated", wintypes.DWORD)]


def start_contained(job, argv, cwd, env):
    # This launcher waits for the supervisor's gate before it can start anything.
    process = subprocess.Popen([sys.executable, "-IB", __file__, *argv], cwd=cwd, env=env,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        job.contain(process.pid)
        process.stdin.write(b"+")
        process.stdin.flush()
    except BaseException:
        process.kill()
        process.wait()
        for stream in (process.stdin, process.stdout, process.stderr):
            stream.close()
        raise
    return process


if __name__ == "__main__":
    # Read one byte without buffering any of the CLI's subsequent stdin.
    if os.read(sys.stdin.fileno(), 1) != b"+":
        raise SystemExit(1)
    raise SystemExit(subprocess.call(sys.argv[1:]))
