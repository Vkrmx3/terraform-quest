# Review of M7b: built work ACCEPTED; release gate not passed (task M7b-r1)

Accepted from the report: five veteran trials (one per chapter), optional, 5 XP once; minimal scan widening for one Archives output with rejection tests; four additive trial routes, 453 identical existing exchanges; paid-hint-on-reload bug fixed with a regression test; wrapped answer labels (600 choice displays at four sizes); six frames with correct tier selectors; routine gate `test`: 257 passed in 119 s.

Profile accepted: copying and slow disks ruled out; antivirus neither proven nor ruled out; the one-CPU cap was not saturated (job CPU/wall .61 to .74), so the tail looks like host contention (host CPU 50 to 70%).

Not passed: `test --all` gave 21 failed, 307 passed in 38 min 34 s, every failure the 30 s deadline. I recommended raising only the wall-clock limit, 30 s to 60 s; the owner replied by voice "Go with the next step", recorded as approval of that recommendation. Retest assigned as M7b-r1.

Limits and pins re-read before the change: 30 s, 512,000,000 B, 8 processes, AWS 3.76.1.
Not verified: any human playthrough.
