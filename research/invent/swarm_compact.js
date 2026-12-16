export const meta = {
  name: 'compact-breakers',
  description: 'Compact fusion track: propose mechanisms per small-device problem, refute each, deep-simulate survivors',
  whenToUse: 'Compact-device (<= 1 m, D-D or aneutronic) mechanism invention in the fusion repo (research/invent/)',
  phases: [
    { title: 'Propose', detail: 'one Opus proposer per wall, 2-3 mechanisms each with a numeric model' },
    { title: 'Refute', detail: 'a fresh Opus refuter per wall; its corrected numbers stand' },
    { title: 'Deep', detail: 'deeper simulation (Fokker-Planck, orbit, PIC) for each survivor' },
    { title: 'Check', detail: 'a fresh Opus checker on each wall\'s deep simulations' },
  ],
}

// Reusable: args = { round: 'r1', walls: [ids to run], extra: 'text added to every brief', stop_after, given } (see below)
// Run from the fusion repo root. Outputs land in research/invent/<wall>-<slug>/.
const A = args || {}
const ROUND = A.round || 'c1'
const EXTRA = A.extra || ''

const WALLS = [
  { id: 'c1', name: 'Ion collisional relaxation (Rider\'s bound)',
    lens: 'Non-thermal schemes (beam-beam, orbiting ions, colliding or recirculating beams, electrostatic wells) lose their energy spread and drag on electrons faster than they fuse: Rider 1995/1997 showed the recirculating power to hold a non-Maxwellian distribution exceeds fusion power for most cases. Seed directions: regimes where the bound is loosest (ratio of fusion to Coulomb cross-section, low Te, ion-ion only, energy recycling at the turning points), what Avalanche-type orbiting-ion traps claim, and the exact recirculation cost of holding the distribution.' },
  { id: 'c2', name: 'Grid and electrode loss and heating',
    lens: 'Gridded IEC devices lose most ions to the cathode grid (transparency ~95 % caps the passes at ~20) and the grid melts at the power that fusion gain would need. Seed directions: virtual cathodes and grid-free wells (Polywell, Penning, Penning-Malmberg, Orbitron-type electrodes), magnetic grid shielding, the electrode and secondary-electron losses that remain, field emission and breakdown at the voltages a 1 m device needs.' },
  { id: 'c3', name: 'Bremsstrahlung at small size',
    lens: 'D-D and aneutronic fuels need high ion energy, and bremsstrahlung and electron losses grow with Z and Te; a small device cannot reabsorb its own radiation and has little volume for fusion against its surface losses. Seed directions: Te << Ti and what holds it at bench scale, density and size regimes, photon recapture or conversion in a 1 m device, the electron energy balance of every non-thermal scheme.' },
  { id: 'c4', name: 'Pulsed-power wall-plug efficiency',
    lens: 'Pinches, plasma focus, MagLIF-like and compression schemes get their gain on the driver energy, but the wall plug pays for capacitor charging, switches, transmission, inductive coupling and unrecovered magnetic energy. Seed directions: the full chain wall plug -> store -> switch -> load -> recovery, measured efficiencies of LTDs, Marx banks, solid-state switches and inductive recovery, rep rate and lifetime at the gain a 1 m device needs.' },
  { id: 'c5', name: 'Confinement at bench volume',
    lens: 'Energy confinement time grows with size (tau_E ~ a^2/chi, IPB98 ~ R^1.97); at <= 1 m the Lawson triple product for D-D or aneutronic fuel needs fields, densities or confinement that magnetic devices of that size have not shown. Seed directions: high-field compact devices (pulsed HTS, FRCs, spheromaks, mirrors with end plugs, dense pinches), what triple product a 1 m device of each type has reached or can, and the heating and coil power it costs.' },
]

const COMMON = `
You are working in the fusion research repo at ~/projects/fusion (public: Hive-RSI-Lab/fusion). Round: ${ROUND}, the compact-device track.
Goal of this track: find mechanisms that let a fusion device about 1 m or smaller, of the kind an individual could build at low cost, reach whole-plant engineering gain Q_eng = gross electric / recirculating electric above 1. Report the scientific gain Q_sci = P_fus / P_absorbed beside it. Fuel: D-D or aneutronic (p-B11, D-He3 if the He-3 source is stated, He3-He3) for anything meant to be built; D-T only as a physics reference row. Most mechanisms are expected to fail; a kill with its number is a result.

Shared kit (use it, do not copy it):
- research/invent/common/physics.py: Bosch-Hale reactivities, p-B11 S-factor (arXiv:2601.00241), bremsstrahlung (Stott, Rider), synchrotron (Albajar), Stix critical energy, ion-electron equilibration, IPB98.
- research/invent/common/ledger.py: Concept(...) and evaluate() give the whole-plant Q_eng with pulsed drivers with recovery, copper coils, direct conversion and an extra_recirc dict. Set R_eq to the device size. Its fixed site load and cryo loads are power-plant figures scaled by R_eq^2: for a bench device, state the real balance of plant (vacuum pumps, cooling, controls, power-supply idle, gas handling) explicitly in extra_recirc with numbers and sources, and use a heat-to-electric efficiency that fits the thermal power (a small ORC or Stirling, not a 0.40 steam plant), with its source.
- Prior work in this repo: fusor/ (a garage D-D fusor build: BUILD.md, safety.md), research/novel/r1/SUMMARY.md and research/novel/r2, r3 (read any folder that touches your problem), and the round-1 invention results in research/invent/SUMMARY.md.
- Python: .envs/sys/bin/python (numpy, scipy) from the repo root. Other envs: .envs/warpx (WarpX PIC), .envs/openmc, .envs/nucdata. A job that may use over 1 GB of memory, or more than 2 CPU cores (a Pool, joblib, MPI, OpenMP threads), or over 10 minutes, must run as: heavy timeout SECONDS <cmd>. heavy may queue for a while: start it with the Bash tool's run_in_background and wait on its output file with h2 wait --until; a foreground call is cut off at 10 minutes and its queue place is lost. Never start such a job around heavy (setsid, nohup, &). GPU: RTX 5060 Ti 8 GB.

The r1 lesson: headline gains came out 2-4x too high because the proposer tuned a parameter until the ledger closed while leaving out the energy channel the invention itself creates (driver power, converter loss, extra radiation, pump power, coil power, electrode loss). Put every such channel in the ledger.

Honesty rules:
- Every cross-section, scaling, rate and efficiency is cited (author, year, journal or arXiv id, equation or table) or tagged [invented]. Tag every assumption [measured], [extrapolated] or [invented].
- A result that leans on an unvalidated assumption is labelled "speculative", never a win.
- Physical laws are not negotiable: energy conservation, the second law (no free sorting of a thermal plasma), Liouville, detailed balance, Rider's non-equilibrium bounds; a mechanism that appears to escape one must have its README state exactly how and what it costs.

House rules: write only inside the folders named in your task. Do not git commit, do not push, do not post on the board. Write no absolute home paths, no personal names, emails or places into files (repo-relative paths only). Save nothing to memory about anyone. ${EXTRA}
`

const MECH_SCHEMA = {
  type: 'object',
  properties: {
    mechanisms: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          slug: { type: 'string', description: 'folder name under research/invent/, starts with the wall id' },
          name: { type: 'string' },
          one_line: { type: 'string', description: 'the mechanism in one sentence' },
          kind: { type: 'string', enum: ['concept', 'multiplier'], description: 'whole device, or a change applied to an existing compact concept' },
          Q_sci: { type: 'number', description: 'P_fus / P_absorbed at the nominal point' },
          size_m: { type: 'number', description: 'largest device dimension, m' },
          fuel: { type: 'string' },
          Q_eng: { type: 'number', description: 'whole-plant Q_eng from model.py at the nominal point' },
          Q_eng_low: { type: 'number' },
          Q_eng_high: { type: 'number' },
          label: { type: 'string', enum: ['credible', 'speculative', 'fails'] },
          decisive_uncertainty: { type: 'string' },
          cheapest_experiment: { type: 'string' },
        },
        required: ['slug', 'name', 'one_line', 'kind', 'Q_eng', 'label', 'decisive_uncertainty', 'cheapest_experiment'],
      },
    },
    rejected_file: { type: 'string', description: 'repo-relative path of the rejected.md written for this wall' },
  },
  required: ['mechanisms', 'rejected_file'],
}

const VERDICT_SCHEMA = {
  type: 'object',
  properties: {
    verdicts: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          slug: { type: 'string' },
          verdict: { type: 'string', enum: ['killed', 'speculative', 'survives'] },
          Q_eng_corrected: { type: 'number' },
          Q_eng_corrected_low: { type: 'number' },
          Q_eng_corrected_high: { type: 'number' },
          fatal_or_main_flaw: { type: 'string' },
          decisive_uncertainty: { type: 'string' },
          cheapest_experiment: { type: 'string' },
          deep_sim: { type: 'string', description: 'the deeper simulation that would test the decisive physics claim (code type, what it resolves, size); empty if killed' },
        },
        required: ['slug', 'verdict', 'Q_eng_corrected', 'fatal_or_main_flaw', 'decisive_uncertainty', 'cheapest_experiment', 'deep_sim'],
      },
    },
  },
  required: ['verdicts'],
}

const DEEP_SCHEMA = {
  type: 'object',
  properties: {
    slug: { type: 'string' },
    method: { type: 'string' },
    result: { type: 'string', description: 'what the deep simulation found, with numbers' },
    claim_holds: { type: 'string', enum: ['yes', 'partly', 'no', 'inconclusive'] },
    Q_eng_after: { type: 'number' },
    files: { type: 'array', items: { type: 'string' } },
  },
  required: ['slug', 'method', 'result', 'claim_holds', 'Q_eng_after', 'files'],
}

const CHECK_SCHEMA = {
  type: 'object',
  properties: {
    checks: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          slug: { type: 'string' },
          sim_sound: { type: 'boolean' },
          problems: { type: 'string' },
          final_verdict: { type: 'string', enum: ['killed', 'speculative', 'survives'] },
          Q_eng_final: { type: 'number' },
          Q_eng_final_low: { type: 'number' },
          Q_eng_final_high: { type: 'number' },
          decisive_uncertainty: { type: 'string' },
          cheapest_experiment: { type: 'string' },
        },
        required: ['slug', 'sim_sound', 'problems', 'final_verdict', 'Q_eng_final', 'decisive_uncertainty', 'cheapest_experiment'],
      },
    },
  },
  required: ['checks'],
}

const proposePrompt = (w) => `${COMMON}
YOUR TASK: you are the proposer for wall ${w.id.toUpperCase()}, ${w.name}.
${w.lens}

Deliverables: 2 or 3 mechanism folders for this wall (the seed directions are seeds, not a list to copy; mechanisms nobody has written up are preferred), plus one rejected.md. Each mechanism folder:

research/invent/${w.id}-<short-slug>/
  model.py   runs in under a few minutes with .envs/sys/bin/python from the repo root, uses common/physics.py and common/ledger.py (sys.path insert of research/invent/common), prints the key physics numbers, Q_sci and the ledger report at a nominal, a pessimistic and an optimistic point.
  README.md  the mechanism; the physics chain step by step with numbers; a table of every input with its citation and tag; the ledger result and which load or channel dominates; the sensitivity (which single assumption moves it below the bar); the decisive uncertainty; the cheapest experiment that would settle it (real lab, rough cost); an honest label (credible / speculative / fails).

research/invent/rejected/${w.id}-compact.md  a table of further mechanisms for this wall that do not reach the bar, each row giving the mechanism, the calculation and the number that rules it out, with citations, written as a physics result like the READMEs.

Run every model.py and make sure the numbers in README.md are the ones it prints. A mechanism that fails the bar can still be delivered if it is the best on this wall and the README says it fails. Aim to finish within about 45 minutes of work. Return the structured result: one entry per mechanism folder, and the path of rejected.md.`

const refutePrompt = (w, mechs) => `${COMMON}
YOUR TASK: you are the refuter for wall ${w.id.toUpperCase()}, ${w.name}. You did not propose these. Your job is to kill them if they deserve it; your corrected numbers will stand over the proposer's.

Mechanisms to attack (folders under research/invent/):
${mechs.map(m => `- ${m.slug}: ${m.name}. ${m.one_line} Claimed Q_eng ${m.Q_eng} (${m.label}).`).join('\n')}

For each one: read README.md and model.py, run model.py, and then try to break it.
- Check each cited number against its source (search the web or the repo's research notes; a misquoted rate is a finding).
- Look for omitted energy channels the mechanism creates, double counting (r1's AFC died counting alpha power twice), parameters tuned to close the ledger, violated conservation laws or second-law sorting, instabilities that the 0-D model hides, engineering limits (wall loading, field, stress, heat flux, driver rep rate, lifetime).
- Recompute with your corrections in research/invent/<slug>/refute.py (it may import model.py) and write research/invent/<slug>/critique.md: each flaw with its effect on Q_eng, your corrected nominal and range, verdict, the decisive uncertainty and the cheapest experiment. Do not edit the proposer's files.

Verdicts: 'killed' if the corrected Q_eng stays well below 1 at about 1 m or less, or a law is broken; 'speculative' if it reaches or approaches Q_eng 1 only on an unvalidated assumption; 'survives' only if it clears Q_eng 1 at about 1 m or less on measured or well-extrapolated physics. Report Q_sci beside every Q_eng. For every non-killed one, specify the deeper simulation that would test its decisive physics claim (Fokker-Planck for a distribution claim, orbit or particle code for a confinement claim, radiation transport for a photon claim), sized to run on this machine (16 GB RAM budget, 8 GB GPU, under an hour).`

const deepPrompt = (w, v) => `${COMMON}
YOUR TASK: deep simulation of research/invent/${v.slug}/ (wall ${w.id.toUpperCase()}). Read its README.md, model.py, critique.md and refute.py first. The refuter's corrected numbers stand: corrected Q_eng ${v.Q_eng_corrected}, verdict ${v.verdict}, main flaw: ${v.fatal_or_main_flaw}. Decisive uncertainty: ${v.decisive_uncertainty}.

The refuter asked for this deeper simulation: ${v.deep_sim}

Build it in research/invent/${v.slug}/deep/ (code plus deep.md). Use an existing code from the .envs if it fits (WarpX in .envs/warpx for PIC; another agent is validating WarpX on the GPU, so prefer a small, self-checked setup), otherwise write a focused solver yourself (Fokker-Planck, orbit integrator, Monte Carlo transport) and validate it on a known case before trusting it (state the check and its result in deep.md). Keep it to this machine: anything that may pass 1 GB of memory, 2 CPU cores or 10 minutes runs through 'heavy timeout SECONDS <cmd>' started in the background (never around heavy with setsid or nohup), aim for under an hour of compute in total. Then write the outcome: does the decisive physics claim hold, partly hold, fail or stay inconclusive; what Q_eng the ledger gives with the simulated numbers (re-run the ledger with them); and append a short "Deep simulation" section to README.md pointing at deep/deep.md (this is the one edit you may make to README.md).`

const checkPrompt = (w, deeps) => `${COMMON}
YOUR TASK: you are a fresh checker for the deep simulations of wall ${w.id.toUpperCase()}. You did not build them. For each folder below read README.md, critique.md and deep/deep.md, re-run the deep code if it runs in a few minutes, and look for: resolution or convergence not checked, conservation violated, boundary conditions that leak or inject energy, a validation case that was not actually passed, a result read off the wrong quantity, a ledger re-run that drops a channel.
${deeps.map(d => `- ${d.slug}: ${d.method}. Claimed: ${d.result} (claim_holds ${d.claim_holds}, Q_eng ${d.Q_eng_after})`).join('\n')}

Write research/invent/<slug>/deep/check.md for each (do not edit other files) and return the final verdict, final Q_eng with a range, the single decisive uncertainty and the cheapest experiment that would settle it. Same verdict rules as the refuter: 'survives' only on measured or well-extrapolated physics; leaning on an unvalidated assumption is 'speculative'.`

const walls = A.walls ? WALLS.filter(w => A.walls.includes(w.id)) : WALLS
// A.stop_after: 'propose' | 'refute' | 'deep' ends each wall's chain early (for a test run).
// A.given: { wallId: proposerResult } reuses an earlier proposer result instead of re-proposing.
const STOP = A.stop_after || ''
const GIVEN = A.given || {}
log(`round ${ROUND}: ${walls.length} walls`)

const results = await pipeline(
  walls,
  (w) => GIVEN[w.id] ? GIVEN[w.id] : agent(proposePrompt(w), { label: `propose:${w.id}`, phase: 'Propose', schema: MECH_SCHEMA, effort: 'high' }),
  async (prop, w) => {
    if (!prop || !prop.mechanisms.length || STOP === 'propose') return { wall: w.id, prop, verdicts: [] }
    const v = await agent(refutePrompt(w, prop.mechanisms), { label: `refute:${w.id}`, phase: 'Refute', schema: VERDICT_SCHEMA, effort: 'high' })
    return { wall: w.id, prop, verdicts: v ? v.verdicts : [] }
  },
  async (r, w) => {
    if (STOP === 'refute') return { ...r, deeps: [] }
    const keep = r.verdicts.filter(v => v.verdict !== 'killed' && v.deep_sim)
    const dropped = r.verdicts.length - keep.length
    if (dropped) log(`${w.id}: ${dropped} killed by refuter, ${keep.length} to deep simulation`)
    const deeps = await parallel(keep.map(v => () =>
      agent(deepPrompt(w, v), { label: `deep:${v.slug}`, phase: 'Deep', schema: DEEP_SCHEMA, effort: 'high' })))
    return { ...r, deeps: deeps.filter(Boolean) }
  },
  async (r, w) => {
    if (!r.deeps.length || STOP === 'deep') return { ...r, checks: [] }
    const c = await agent(checkPrompt(w, r.deeps), { label: `check:${w.id}`, phase: 'Check', schema: CHECK_SCHEMA, effort: 'high' })
    return { ...r, checks: c ? c.checks : [] }
  },
)

return results.filter(Boolean)
