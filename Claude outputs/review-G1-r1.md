# Review of G1-r1: STOPPED AT THE SECRETS SCAN, correctly; exception granted narrowly

Preflight passed: the reviewer files were committed (`ca1614c`), the tree was clean, the fetch worked and `origin/main` (`cd5b202`) is an ancestor of HEAD, 35 commits ahead. Nothing was pushed or tagged. The scan was thorough (every blob in all 35 commits, 565 blobs, 527 files at HEAD; no file over 5 MB; 191 PNG captures; no tracked `.tools`, `node_modules` or `dist`). It found two credential-shaped strings and stopped, as the task required. I opened the four files and checked them myself: they are AWS's published documentation example credential pair, used as teaching fixtures (a "key in a note" rejection level), and identical on the public `origin/main`. Approved for publication, narrowly, at the four blob IDs listed in the next task (the values themselves are deliberately not quoted here).

Accepted without rewriting history: one author and committer identity (a GitHub noreply address, already public) and a Copilot co-author trailer; a Windows account name, project folder paths and one session identifier in some report files. These disclose a username and folder layout, not credentials. A scrub would need a history rewrite, which I will not do.

Found along the way: `.github\workflows\ci.yml` already exists on `origin/main` (Windows CI), contrary to my assumption in G1. Pushing `web-game` may trigger it; allowed, record only.

Not verified by me: the agent's scan beyond reading the report and checking the four named files.
