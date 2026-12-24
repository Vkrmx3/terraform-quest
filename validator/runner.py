import sys


def backend():
    if sys.platform == "win32":
        from . import winjob as job
    elif sys.platform == "linux":
        from . import posixjob as job
    else:
        raise ValueError("A Windows Job Object or verified Linux cgroup v2 is required.")
    return job
