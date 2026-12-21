"""Process membership for an explicitly contained Windows child tree.

No job event is assumed reliable by itself: require kernel accounting to equal
distinct observed process IDs, and zero active members before accepting a
complete inventory. The launched process is suspended until attached; no
breakaway flags, no shell, and kill-on-close protect only this new job.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
import subprocess

MAX_MEMBERS = 4096
CREATE_SUSPENDED = 0x00000004
KILL_ON_JOB_CLOSE = 0x00002000
JOB_BASIC_ACCOUNTING = 1
JOB_BASIC_PROCESS_IDS = 3
JOB_ASSOCIATE_PORT = 7
JOB_EXTENDED_LIMITS = 9
NEW_PROCESS = 6
EXIT_PROCESS = 7
ABNORMAL_EXIT_PROCESS = 8
WAIT_TIMEOUT = 258


class JobInventoryHold(RuntimeError):
    """No complete, confined process observation could be established."""


class Inventory:
    """Independent accounting gate; notifications and snapshots are evidence."""

    def __init__(self, root_pid: int):
        if type(root_pid) is not int or root_pid <= 0:
            raise JobInventoryHold("BSA499_INVALID_ROOT_PID")
        self.root_pid = root_pid
        self.seen = {root_pid}

    def observe(self, members) -> None:
        for pid in members:
            if type(pid) is not int or pid <= 0:
                raise JobInventoryHold("BSA499_INVALID_JOB_MEMBER")
            self.seen.add(pid)
            if len(self.seen) > MAX_MEMBERS:
                raise JobInventoryHold("BSA499_JOB_MEMBER_BOUND_EXCEEDED")

    def complete(self, total: int, active: int) -> bool:
        return (type(total) is int and type(active) is int
                and active == 0 and 1 <= total <= MAX_MEMBERS
                and total == len(self.seen))


class _BasicLimit(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong),
                ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD)]


class _IOCounters(ctypes.Structure):
    _fields_ = [(name, ctypes.c_ulonglong) for name in
                ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                 "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class _ExtendedLimit(ctypes.Structure):
    _fields_ = [("BasicLimitInformation", _BasicLimit),
                ("IoInfo", _IOCounters),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]


class _AssociatePort(ctypes.Structure):
    _fields_ = [("CompletionKey", ctypes.c_void_p),
                ("CompletionPort", wintypes.HANDLE)]


class _Accounting(ctypes.Structure):
    _fields_ = [(name, ctypes.c_longlong) for name in
                ("TotalUserTime", "TotalKernelTime", "ThisPeriodTotalUserTime",
                 "ThisPeriodTotalKernelTime")] + [
                    (name, wintypes.DWORD) for name in
                    ("TotalPageFaultCount", "TotalProcesses", "ActiveProcesses",
                     "TotalTerminatedProcesses")]


class _ActiveIDs(ctypes.Structure):
    _fields_ = [("NumberOfAssignedProcesses", wintypes.DWORD),
                ("NumberOfProcessIdsInList", wintypes.DWORD),
                ("ProcessIdList", ctypes.c_size_t * MAX_MEMBERS)]


class WindowsJob:
    """Own a single kill-on-close job and its completion port."""

    def __init__(self):
        if os.name != "nt":
            raise JobInventoryHold("BSA499_WINDOWS_ONLY")
        self.job = None
        self.port = None
        self.inventory = None
        k = self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = wintypes.HANDLE
        dword = wintypes.DWORD
        ptr = ctypes.c_void_p
        k.CreateJobObjectW.argtypes = [ptr, wintypes.LPCWSTR]
        k.CreateJobObjectW.restype = handle
        k.CreateIoCompletionPort.argtypes = [handle, handle, ctypes.c_size_t, dword]
        k.CreateIoCompletionPort.restype = handle
        k.SetInformationJobObject.argtypes = [handle, ctypes.c_int, ptr, dword]
        k.SetInformationJobObject.restype = wintypes.BOOL
        k.AssignProcessToJobObject.argtypes = [handle, handle]
        k.AssignProcessToJobObject.restype = wintypes.BOOL
        k.QueryInformationJobObject.argtypes = [
            handle, ctypes.c_int, ptr, dword, ctypes.POINTER(dword)]
        k.QueryInformationJobObject.restype = wintypes.BOOL
        k.GetQueuedCompletionStatus.argtypes = [
            handle, ctypes.POINTER(dword), ctypes.POINTER(ctypes.c_size_t),
            ctypes.POINTER(ptr), dword]
        k.GetQueuedCompletionStatus.restype = wintypes.BOOL
        k.TerminateJobObject.argtypes = [handle, wintypes.UINT]
        k.TerminateJobObject.restype = wintypes.BOOL
        k.CloseHandle.argtypes = [handle]
        k.CloseHandle.restype = wintypes.BOOL
        try:
            self.job = k.CreateJobObjectW(None, None)
            self.port = k.CreateIoCompletionPort(ctypes.c_void_p(-1), None, 0, 1)
            if not self.job or not self.port:
                raise JobInventoryHold("BSA499_JOB_OR_PORT_UNAVAILABLE")
            limits = _ExtendedLimit()
            limits.BasicLimitInformation.LimitFlags = KILL_ON_JOB_CLOSE
            self._set(JOB_EXTENDED_LIMITS, limits)
            self._set(JOB_ASSOCIATE_PORT, _AssociatePort(1, self.port))
        except BaseException:
            self.close()
            raise

    def _set(self, kind, value):
        if not self.k.SetInformationJobObject(self.job, kind, ctypes.byref(value),
                                              ctypes.sizeof(value)):
            raise JobInventoryHold("BSA499_JOB_CONFIGURATION_FAILED")

    def _query(self, kind, value):
        if not self.k.QueryInformationJobObject(
                self.job, kind, ctypes.byref(value), ctypes.sizeof(value), None):
            raise JobInventoryHold("BSA499_JOB_QUERY_INCOMPLETE")
        return value

    def attach(self, proc):
        if self.inventory is not None or proc.poll() is not None:
            raise JobInventoryHold("BSA499_JOB_ROOT_NOT_AVAILABLE")
        self.inventory = Inventory(proc.pid)
        # CPython's live Popen handle identifies the exact suspended process;
        # never look up/assign an unrelated process by a recycled PID.
        if not self.k.AssignProcessToJobObject(self.job, int(proc._handle)):
            raise JobInventoryHold("BSA499_JOB_ASSIGNMENT_FAILED")

    def collect(self) -> tuple[int, int]:
        if self.inventory is None:
            raise JobInventoryHold("BSA499_JOB_UNASSIGNED")
        # Completion notifications may be lost. Kernel totals independently
        # detect that, including a descendant that starts and exits quickly.
        for _ in range(MAX_MEMBERS * 4):
            message = wintypes.DWORD()
            key = ctypes.c_size_t()
            value = ctypes.c_void_p()
            ok = self.k.GetQueuedCompletionStatus(
                self.port, ctypes.byref(message), ctypes.byref(key),
                ctypes.byref(value), 0)
            if not ok:
                if ctypes.get_last_error() == WAIT_TIMEOUT and not value.value:
                    break
                raise JobInventoryHold("BSA499_JOB_NOTIFICATION_INCOMPLETE")
            if key.value != 1:
                raise JobInventoryHold("BSA499_WRONG_JOB_NOTIFICATION")
            if message.value in (NEW_PROCESS, EXIT_PROCESS, ABNORMAL_EXIT_PROCESS):
                self.inventory.observe([int(value.value or 0)])
        else:
            raise JobInventoryHold("BSA499_JOB_NOTIFICATION_BOUND_EXCEEDED")
        active = self._query(JOB_BASIC_PROCESS_IDS, _ActiveIDs())
        if (active.NumberOfAssignedProcesses != active.NumberOfProcessIdsInList
                or active.NumberOfProcessIdsInList > MAX_MEMBERS):
            raise JobInventoryHold("BSA499_JOB_SNAPSHOT_INCOMPLETE")
        self.inventory.observe(int(active.ProcessIdList[i])
                               for i in range(active.NumberOfProcessIdsInList))
        counts = self._query(JOB_BASIC_ACCOUNTING, _Accounting())
        return int(counts.TotalProcesses), int(counts.ActiveProcesses)

    def terminate(self):
        if self.job and not self.k.TerminateJobObject(self.job, 97):
            raise JobInventoryHold("BSA499_JOB_TERMINATION_FAILED")

    def close(self):
        # The last job handle kills any remaining associated process; the
        # completion port carries only our own job notifications.
        if self.job:
            self.k.CloseHandle(self.job)
            self.job = None
        if self.port:
            self.k.CloseHandle(self.port)
            self.port = None



class _ThreadEntry(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                ("th32ThreadID", wintypes.DWORD), ("th32OwnerProcessID", wintypes.DWORD),
                ("tpBasePri", wintypes.LONG), ("tpDeltaPri", wintypes.LONG),
                ("dwFlags", wintypes.DWORD)]


def resume_suspended(proc):
    """Resume exactly the one initial thread of the contained suspended root."""
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    for name in ("Thread32First", "Thread32Next"):
        function = getattr(k, name)
        function.argtypes = [wintypes.HANDLE, ctypes.POINTER(_ThreadEntry)]
        function.restype = wintypes.BOOL
    k.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenThread.restype = wintypes.HANDLE
    k.GetProcessIdOfThread.argtypes = [wintypes.HANDLE]
    k.GetProcessIdOfThread.restype = wintypes.DWORD
    k.ResumeThread.argtypes = [wintypes.HANDLE]
    k.ResumeThread.restype = wintypes.DWORD
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.CloseHandle.restype = wintypes.BOOL
    snapshot = k.CreateToolhelp32Snapshot(4, 0)  # TH32CS_SNAPTHREAD
    if not snapshot or snapshot == ctypes.c_void_p(-1).value:
        raise JobInventoryHold("BSA499_INITIAL_THREAD_SNAPSHOT_UNAVAILABLE")
    try:
        item = _ThreadEntry()
        item.dwSize = ctypes.sizeof(item)
        if not k.Thread32First(snapshot, ctypes.byref(item)):
            raise JobInventoryHold("BSA499_INITIAL_THREAD_SNAPSHOT_EMPTY")
        members = []
        for _ in range(100000):
            if item.th32OwnerProcessID == proc.pid:
                members.append(int(item.th32ThreadID))
            item.dwSize = ctypes.sizeof(item)
            if not k.Thread32Next(snapshot, ctypes.byref(item)):
                if ctypes.get_last_error() != 18:  # ERROR_NO_MORE_FILES
                    raise JobInventoryHold("BSA499_INITIAL_THREAD_SNAPSHOT_INCOMPLETE")
                break
        else:
            raise JobInventoryHold("BSA499_INITIAL_THREAD_SNAPSHOT_BOUND")
    finally:
        k.CloseHandle(snapshot)
    if len(members) != 1 or proc.poll() is not None:
        raise JobInventoryHold("BSA499_SUSPENDED_ROOT_THREAD_AMBIGUOUS")
    thread = k.OpenThread(0x0002 | 0x0800, False, members[0])
    if not thread:
        raise JobInventoryHold("BSA499_SUSPENDED_ROOT_THREAD_UNAVAILABLE")
    try:
        if k.GetProcessIdOfThread(thread) != proc.pid or proc.poll() is not None:
            raise JobInventoryHold("BSA499_SUSPENDED_ROOT_IDENTITY_CHANGED")
        if k.ResumeThread(thread) != 1:
            raise JobInventoryHold("BSA499_SUSPENDED_ROOT_RESUME_UNVERIFIED")
    finally:
        k.CloseHandle(thread)


def launch_contained(job, args, *, popen=None, resume=None, **kwargs):
    """Attach before resume, or terminate the suspended process, never run it."""
    if (os.name != "nt" or kwargs.get("shell") is not False
            or not kwargs.get("creationflags", 0) & getattr(subprocess, "CREATE_NO_WINDOW", 0)
            or kwargs.get("creationflags", 0) & 0x01000000):
        raise JobInventoryHold("BSA499_WINDOWLESS_CONTAINMENT_REQUIRED")
    popen = subprocess.Popen if popen is None else popen
    resume = resume_suspended if resume is None else resume
    kwargs["creationflags"] |= CREATE_SUSPENDED
    proc = popen(args, **kwargs)
    try:
        job.attach(proc)
        resume(proc)
        return proc
    except BaseException as exc:
        try:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=3)
        finally:
            # Even if attach or resume partially succeeded, no orphan leaves
            # our job alive. If attachment failed the root remains suspended.
            job.close()
        if isinstance(exc, Exception):
            raise JobInventoryHold("BSA499_SUSPENDED_LAUNCH_NOT_VERIFIED") from exc
        raise
