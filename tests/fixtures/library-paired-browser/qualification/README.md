# Matched Linux Library qualification

This is the private F200 5.0.59 timing rebind, not a completed performance result. It uses the existing paired Browser actor, native multiplayer/observer owner and exact retained independent Linux scoring scripts. It changes no player code, timing action, retained-refresh window, measurement tolerance or archive of an earlier run. The original sealed final .57 symmetric placement controller and scorer bodies are not available here: this is a separately declared same-host comparison with the same acceptance endpoint counts and tolerances, not a byte-identical repetition of that prior final cohort.

The exact stock schedule is two unscored warmups, two published A/A controls, then four alternating published/candidate blocks (12 sessions). The fixed published cold-restart save is used only for the two identical-package controls; both warmups and each scored arm use the existing matched fixed-seed workload and their own ordinary generated restart saves. The unchanged independent scorer requires 32 A/A and 32 candidate endpoints: 12 actual peer UI durations, two save-ready durations, six OS lifetime resident peaks and 12 retained-window private+swap/working-set medians. It retains 26 periodic diagnostic endpoints and six growth comparisons. Practical/relative tolerances remain 5 ms, 0.25 s, 64 MiB and 10%; no extensions. No Linux paged-peak counter is invented. A/A failure stops before scoring. A non-passing comparison status fails the controller rather than being reported as a successful qualification.

The controller and isolated displays use logical CPUs 0 and 4. The server, English and German clients use independent physical sibling pairs 1/5, 2/6 and 3/7 respectively. One software renderer worker is requested. The placement observer only accesses exact engine descendants of the specific controller and session-config paths. Once the actual join and GameUpdate thread are visible it isolates GameUpdate on the first logical CPU of the role pair, with all other actor threads on the sibling, and requires exact kernel affinity readback before and after actual profiler markers. A missing selected engine identity, missing or nonunique GameUpdate, detected post-marker drift or missing six initial/restart peer records refuses the placement gate. Its scheduler counters are diagnostic; they do not replace wall-clock measurements.

## Execution

Use the selected exclusive authorized Linux timing lane only, with no other native or build work. The stage program hashes the exact retained prior packet, owner, scoring programs, original fixture archives, graphical engine, published baseline, private frozen candidate and fixed restart; validates the changed registered selector/projection and current free-space allowance; then creates only a new job-owned stage. No native process or library activation is launched by staging. Keep original save inputs read-only and preserve all failure receipts.

From a clean current checkout, set the exact new external data and terminal paths, for example:

```sh
repo=/path/to/qualified/reviewed/checkout
job=mir559-f200-library-matched-jules-r01
data="$HOME/.local/state/mir/native-data/$job"
terminal="$HOME/.local/state/mir/native-dispatch-results/$job"
stage="$repo/build/p/$job"
python3.13 -B "$repo/tests/fixtures/library-paired-browser/qualification/Stage-LinuxMatched.py" --repo "$repo" --data "$data" --terminal "$terminal" --validate-only
python3.13 -B "$repo/tests/fixtures/library-paired-browser/qualification/Stage-LinuxMatched.py" --repo "$repo" --data "$data" --terminal "$terminal"
input_sha=$(sha256sum "$stage/inputs.json" | cut -d' ' -f1 | tr a-f A-F)
LP_NUM_THREADS=1 /usr/bin/taskset -c 0,4 /usr/bin/pwsh -NoProfile -NonInteractive -File "$stage/Invoke-LibraryMatched-Linux.ps1" -InputPath "$stage/inputs.json" -InputSha256 "$input_sha" -TerminalRoot "$terminal" -CheckOnly
```

Review the staged exact inputs and CheckOnly receipt. The responsible coordinator may then use the generated hash-bound Linux timing launcher via the already authorized sole native lane (not as an ordinary unguided command). The governed data destination is outside the checkout on ext4: private display creation requires Unix domain sockets and exact native file permission checks, which the available exFAT evidence volume cannot provide. Reserve all twelve bounded 64 MiB completed-case retentions plus the full single active-case budgets and terminal/stage peaks above the existing filesystem reserve; the owner measures logical/allocated bytes of each finished case and refuses a new one if its retention exceeds the plan. After terminal exit, independently verify actual native artifacts, process and display closure, A/A and score reports, both archive identities, placement receipts and library restoration before recording the result or retiring disposable outputs. Seal and verify retained evidence on the external evidence volume before reclaiming owned ext4 output.
