"""User-mode Windows Job Object. The first worker instruction runs *after* assignment."""

import _winapi
import ctypes as C
import subprocess
import time
from contextlib import ExitStack
from ctypes.wintypes import BOOL, DWORD, HANDLE, LPCWSTR

MEMORY = 512_000_000
PROCESSES = 8
SECONDS = 30
ACTIVE_LIMIT, JOB_MEMORY, DIE_ON_ERROR, KILL_ON_CLOSE = 0x8, 0x200, 0x400, 0x2000
FLAGS = ACTIVE_LIMIT | JOB_MEMORY | DIE_ON_ERROR | KILL_ON_CLOSE
EXTENDED, CPU_CONTROL, ASSOCIATE_PORT = 9, 15, 7
HARD_CAP = 0x1 | 0x4  # ENABLE | HARD_CAP
SIZE = C.c_size_t
kernel = C.WinDLL("kernel32", use_last_error=True)


def api(name, result, *args):
    func = getattr(kernel, name)
    func.restype, func.argtypes = result, args
    return func


class Basic(C.Structure):
    _fields_ = [
        ("process_time", C.c_int64),
        ("job_time", C.c_int64),
        ("flags", DWORD),
        ("min_ws", SIZE),
        ("max_ws", SIZE),
        ("active", DWORD),
        ("affinity", SIZE),
        ("priority", DWORD),
        ("scheduling", DWORD),
    ]


class Extended(C.Structure):
    _fields_ = [
        ("basic", Basic),
        ("io_counters", C.c_uint64 * 6),
        ("process_memory", SIZE),
        ("job_memory", SIZE),
        ("peak_process", SIZE),
        ("peak_job", SIZE),
    ]


class Cpu(C.Structure):
    _fields_ = [("flags", DWORD), ("rate", DWORD)]


class Port(C.Structure):
    _fields_ = [("key", SIZE), ("handle", HANDLE)]


class Accounting(C.Structure):
    _fields_ = [
        ("times", C.c_int64 * 4),
        ("faults", DWORD),
        ("total", DWORD),
        ("active", DWORD),
        ("terminated", DWORD),
    ]


create_job = api("CreateJobObjectW", HANDLE, C.c_void_p, LPCWSTR)
set_info = api("SetInformationJobObject", BOOL, HANDLE, DWORD, C.c_void_p, DWORD)
query_info = api("QueryInformationJobObject", BOOL, HANDLE, DWORD, C.c_void_p, DWORD, C.c_void_p)
assign = api("AssignProcessToJobObject", BOOL, HANDLE, HANDLE)
is_member = api("IsProcessInJob", BOOL, HANDLE, HANDLE, C.POINTER(BOOL))
terminate = api("TerminateJobObject", BOOL, HANDLE, DWORD)
resume = api("ResumeThread", DWORD, HANDLE)
processor_count = api("GetActiveProcessorCount", DWORD, C.c_ushort)
create_port = api("CreateIoCompletionPort", HANDLE, HANDLE, HANDLE, SIZE, DWORD)
dequeue = api(
    "GetQueuedCompletionStatus",
    BOOL,
    HANDLE,
    C.POINTER(DWORD),
    C.POINTER(SIZE),
    C.POINTER(C.c_void_p),
    DWORD,
)


class LimitError(RuntimeError):
    """A required job limit could not be enforced, or was reached."""


def checked(ok, operation):
    if not ok:
        raise LimitError(f"{operation}: {C.WinError(C.get_last_error())}")
    return ok


def cpu_rate():
    count = checked(processor_count(0xFFFF), "count logical processors")
    return checked(10_000 // count, "compute one-CPU job rate")


def peak_job_bytes(job=None):
    limits = Extended()
    checked(query_info(job, EXTENDED, C.byref(limits), C.sizeof(limits), None), "read job peak")
    return limits.peak_job


def configure(job):
    limits = Extended()
    limits.basic.flags, limits.basic.active, limits.job_memory = FLAGS, PROCESSES, MEMORY
    for kind, settings in [(EXTENDED, limits), (CPU_CONTROL, Cpu(HARD_CAP, cpu_rate()))]:
        checked(set_info(job, kind, C.byref(settings), C.sizeof(settings)), "set job limits")
    verify(job)


def verify(job=None):
    limits, cpu = Extended(), Cpu()
    for kind, settings in [(EXTENDED, limits), (CPU_CONTROL, cpu)]:
        checked(
            query_info(job, kind, C.byref(settings), C.sizeof(settings), None), "read job limits"
        )
    if (
        limits.basic.flags & FLAGS != FLAGS
        or limits.basic.flags & 0x1800  # no breakaway
        or limits.job_memory != MEMORY
        or limits.basic.active != PROCESSES
        or cpu.flags != HARD_CAP
        or cpu.rate != cpu_rate()
    ):
        raise LimitError("Required job memory, process, CPU or kill-on-close limits are missing.")


def packet(port, wait_ms):
    message, key, process_id = DWORD(), SIZE(), C.c_void_p()
    if not dequeue(port, C.byref(message), C.byref(key), C.byref(process_id), wait_ms):
        if C.get_last_error() == _winapi.WAIT_TIMEOUT:
            return None
        checked(False, "read job notification")
    return message.value


def supervise(proc, port, deadline):
    violations = {3: "active process limit", 9: "process memory limit", 10: "job memory limit"}
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise LimitError("Submission exceeded its wall-clock deadline.")
        exited = _winapi.WaitForSingleObject(proc, 0) == _winapi.WAIT_OBJECT_0
        event = packet(port, 0 if exited else min(50, int(remaining * 1000)))
        if event in violations:
            raise LimitError(f"Submission exceeded the {violations[event]}.")
        if exited and event is None:
            return _winapi.GetExitCodeProcess(proc)


def stop_tree(job):
    checked(terminate(job, 1), "terminate job tree")
    # TerminateJobObject is asynchronous; grandchildren may still hold the workspace as cwd.
    deadline = time.monotonic() + 3
    counts = Accounting()
    while True:
        checked(query_info(job, 1, C.byref(counts), C.sizeof(counts), None), "wait for job tree")
        if not counts.active:
            return
        if time.monotonic() >= deadline:
            raise LimitError("Job tree did not finish terminating.")
        time.sleep(0.01)


def run_limited(args, cwd, env, *, timeout=SECONDS, usage=None):
    if not 0 < timeout <= SECONDS:
        raise LimitError("Invalid wall-clock budget.")
    start = time.monotonic()
    deadline = start + timeout
    with ExitStack() as stack:
        job = checked(create_job(None, None), "create job")
        stack.callback(_winapi.CloseHandle, job)
        configure(job)
        port = checked(create_port(HANDLE(-1), None, 0, 1), "create job notification port")
        stack.callback(_winapi.CloseHandle, port)
        assoc = Port(1, port)
        checked(set_info(job, ASSOCIATE_PORT, C.byref(assoc), C.sizeof(assoc)), "monitor job")
        proc, thread, _, _ = _winapi.CreateProcess(
            str(args[0]),
            subprocess.list2cmdline(args),
            None,
            None,
            False,
            0x4 | subprocess.CREATE_NO_WINDOW,
            env,
            str(cwd),
            subprocess.STARTUPINFO(),
        )
        stack.callback(_winapi.CloseHandle, thread)
        stack.callback(_winapi.CloseHandle, proc)
        assigned = False
        try:
            checked(assign(job, proc), "assign suspended worker to job")
            assigned = True
            member = BOOL()
            checked(is_member(proc, job, C.byref(member)), "verify worker job membership")
            if not member.value:
                raise LimitError("Worker is not in the configured job.")
            if resume(thread) != 1:
                raise LimitError("Could not resume the assigned worker safely.")
            return supervise(proc, port, deadline)
        except LimitError as exc:
            if assigned:
                exc.add_note(
                    f"Job: {time.monotonic() - start:.3f} s, peak {peak_job_bytes(job)} bytes."
                )
            raise
        finally:
            stopped = time.monotonic()
            if assigned:
                try:
                    if usage is not None:
                        usage.update(stopped_at=stopped, peak_job_bytes=peak_job_bytes(job))
                finally:
                    stop_tree(job)
            else:
                _winapi.TerminateProcess(proc, 1)
            _winapi.WaitForSingleObject(proc, 2000)
