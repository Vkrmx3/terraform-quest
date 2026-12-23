# Review of M7b-r3: M7b ACCEPTED as built; Godot release gate RETIRED

Run: 318 passed, 10 failed in 22 min 36 s. The ten failures were all Godot launcher tests that could not bind 127.0.0.1:8765 (port already in use) and never submitted a grade. All 73 real grades produced their intended result; median 15.0 s, slowest 56.7 s (host CPU about 100%), three over 30 s, one over 45 s, none over 60 s. The 60 s limit was needed and is sufficient on that evidence. Limits and pins unchanged (60 s, 512,000,000 B, 8 processes, AWS 3.76.1).

Decision (owner, 2026-12-23): Godot is dropped. The ten failing tests are retired with it. M7c is cancelled. The checker, levels, trials and API are unchanged and carry on into the web version (W1a).

Not verified: the three Godot campaigns and seven live game scenarios on this revision; any human playthrough of the Godot game.
