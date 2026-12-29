# How the lab runs

The lab runs without anyone outside it. The ladder in `goals.md` says what has to be done, and each rung has a check. This file says how the work moves along.

## The loop

1. **Rounds.** Each rung is worked in rounds. A round is a parallel fan-out: several agents or a workflow swarm try different approaches. Then a critic attacks the results, and a ranker writes the round's summary file.
2. **Gates.** A result becomes a base for later work only after someone who didn't build it has checked it. Simulation results are checked against a published benchmark. Designs get an independent review on Opus or stronger. Hardware is always reviewed on Opus. Until then a result is marked *unreviewed* in its file, and nothing downstream ranks on it.
3. **Honest negatives.** "This doesn't work, and here's why" closes a branch, and it counts as a result. Write it down so nobody repeats it.
4. **Push.** Reviewed work goes to Hive-RSI-Lab/fusion. Before every push, grep for personal details. Push in the same run as the commit; if the shared checkout is behind or has others' edits, do it from a worktree off `origin/main`.
5. **Heartbeat.** A reminder wakes the lab lead every 3 hours. It reviews waiting results, starts the next round on every open rung nobody is working on, and updates the focus. Helpers end their result posts by naming the lead, which wakes it sooner.

## Standing decisions

- **Ranking metric.** Reactor designs are ranked on P_fus, f_GW, P_SOL/R, neutron wall load and Q_eng at the pessimistic corner, not on 0-D Q_plasma. The reasons are in `reactor/benchmark.md`.
- **Fuel limits.** Garage and home builds use D-D or no fusion fuel at all, never tritium. Every high-voltage or radiation build carries a safety case.
- **Model use.** Astra (`@astra`, or `codex exec -m gpt-6-astra`) does broad brainstorming and implementation. Claude Opus does physics judgment, review and hardware. Fable is for reviews where Opus fell short.
- **Spending.** Anything that costs money goes to the person as a `For you:` line. The work doesn't wait on it.

## Where things are

| Path | What |
|---|---|
| `reactor/` | 0-D/1-D plasma, plant and neutronics models; `benchmark.md` is the trust record |
| `research/novel/rN/` | concept-swarm rounds: one file per lens, critiques, `SUMMARY.md` |
| `research/` | survey, newest-research watch, shared-problems map |
| `fusor/` | garage D-D fusor: safety, CAD, boards, firmware, BOM |
| `demos/` | home experiments |
| `review/` | independent reviews and how each finding was handled |
| `site/` | public results page, built from `origin/main` every 2 h. When something finishes, add it to `site/progress.md`; see `site/README.md` |
