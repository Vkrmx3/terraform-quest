# Review of M7b-r2: no release run (host memory); guard lowered (task M7b-r3)

Re-read: winjob.py SECONDS 60, MEMORY 512_000_000, PROCESSES 8; versions.toml AWS 3.76.1. The agent's observer failed on a COMSPEC lookup (fixed, no tests started) and then correctly stopped when available memory fell from 2.2 GB to 1.09 GB, under my 1.2 GB gate. Free memory on this shared host swings 0.9 to 2.2 GB within minutes, so a high gate cannot be relied on. Guard lowered to 600 MB at launch, with waiting up to 10 minutes; load is measured, not gated.

Not verified: whether 60 s holds across a full release run; any human playthrough.
