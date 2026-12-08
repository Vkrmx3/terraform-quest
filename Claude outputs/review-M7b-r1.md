# Review of M7b-r1: 60 s change ACCEPTED; release run still to do (task M7b-r2)

Re-read: winjob.py SECONDS 60, MEMORY 512_000_000, PROCESSES 8; versions.toml AWS 3.76.1. Only the wall clock changed, as approved ("Go with the next step", recorded in DECISIONS.md). One deadline per grade; Godot and curl wait 70 s, server shutdown 65 s. Deadline kill test runs at the real default. lint passes; test 257 passed in 119 s; 530 identical API exchanges.

Release run did not happen: host had 1.47 to 1.57 GB free, below my 2 GB gate. Gate lowered to 1.2 GB (a testing gate, not a product limit); the host load is now measured during the run instead.

Not verified: whether 60 s suffices over a full campaign; any human playthrough.
