export const meta = {
  name: 'wall-breakers',
  description: 'Fusion invention swarm: propose mechanisms per physics wall, refute each, deep-simulate survivors',
  whenToUse: 'A new round of first-principles fusion mechanism invention in the fusion repo (research/invent/)',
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
const ROUND = A.round || 'r1'
const EXTRA = A.extra || ''

const WALLS = [
  { id: 'w1', name: 'Radiation: bremsstrahlung and synchrotron',
    lens: 'Electron radiation caps advanced fuels (D-He3, p-B11) and hot plasmas. Seed directions: photon recapture and reflection, Te << Ti operation and what holds it, spectrum-selective walls, photon-to-electric conversion of the X-ray flux, suppressing emission at source.' },
  { id: 'w2', name: 'Transport across the field',
    lens: 'Cross-field heat and particle loss sets size and therefore every fixed load. The heat is carried by turbulence, neoclassical transport and orbit loss. Seed directions: removing the turbulent drive (shear flow, field geometry, electric fields, kinetic stabilisation, large-orbit ions), and confinement schemes where the energy-carrying ions are not thermal.' },
  { id: 'w3', name: 'Cross-section and reactivity',
    lens: 'Reactivity per unit pressure sets power density. Seed directions: the part of the distribution that reacts, nuclear structure (resonances, spin, isomers), keeping a beam or tail away from Maxwellian at an affordable power cost, channeling alpha energy into fuel ions instead of electrons, catalysis.' },
  { id: 'w4', name: 'Recirculating power',
    lens: 'On the ARC ledger the heating and current drive draw (89 MW) and site loads dominate the recirculating power. Seed directions: removing the need for driven current or heating, wall-plug efficiency of drivers, recovering pulsed or magnetic energy, self-sustained burn control, cryo and site loads that scale with size.' },
  { id: 'w5', name: 'Ash and fuel cycle',
    lens: 'Helium ash dilutes fuel; tritium breeding and inventory cost power and size; He-3 has no supply. Seed directions: selective ash removal (and getting its energy back), fuel cycles that breed their own scarce isotope in the plasma, fuel-cycle loads per MW, burn fraction.' },
  { id: 'w6', name: 'First wall, neutrons and materials',
    lens: 'Wall loading caps power density and the blanket sets M_n. Seed directions: energy multiplication in the blanket, structure-free or flowing walls, moving the neutron energy where it is worth more (higher temperature, fission-free multiplication), and what lets a smaller device carry the same power.' },
  { id: 'w7', name: 'Heat-to-electricity conversion',
    lens: 'eta_th 0.40 throws away 60 % of all fusion energy. Seed directions: direct conversion of charged particles (electrostatic, travelling wave, inductive), very high temperature cycles a liquid blanket could feed, topping cycles, converting X-rays or neutrons more directly.' },
  { id: 'hx', name: 'Cross-wall hybrids',
    lens: 'Combinations nobody has published where breaking one wall unlocks another (for example a radiation trick that only pays with direct conversion, or a transport gain that only matters with an aneutronic fuel). Each hybrid must model every wall it touches.' },
]

const COMMON = `
You are working in the fusion research repo at ~/projects/fusion (public: Hive-RSI-Lab/fusion). Round: ${ROUND}.
Goal of the whole swarm: invent fusion mechanisms from first principles that beat the ARC-class HTS tokamak on the whole-plant engineering gain Q_eng = gross electric / recirculating electric. The bar is Q_eng about 2 (research/invent/common/ledger.py: ARC V0 point scores 1.84 on the full ledger, ARC 2015 with its own blanket 1.97).

Shared kit (use it, do not copy it):
- research/invent/common/physics.py: Bosch-Hale reactivities, p-B11 S-factor (arXiv:2601.00241), bremsstrahlung (Stott, Rider), synchrotron (Albajar), Stix critical energy, ion-electron equilibration, IPB98.
- research/invent/common/ledger.py: Concept(...) and evaluate() give the whole-plant Q_eng with the same loads as reactor/plant.py (site, cryo, pumps, fuel cycle, heating at wall-plug efficiency) plus direct conversion, pulsed drivers with recovery, copper coils and an extra_recirc dict. Every mechanism is scored with it, either as a full concept or as a change to ledger.arc_reference().
- Python: .envs/sys/bin/python (numpy, scipy) from the repo root. Other envs: .envs/warpx (WarpX PIC), .envs/openmc, .envs/nucdata. A job that may use over 1 GB of memory, or more than 2 CPU cores (a Pool, joblib, MPI, OpenMP threads), or over 10 minutes, must run as: heavy timeout SECONDS <cmd>. heavy may queue for a while: start it with the Bash tool's run_in_background and wait on its output file with h2 wait --until; a foreground call is cut off at 10 minutes and its queue place is lost. Never start such a job around heavy (setsid, nohup, &): an unqueued multi-core job pushes the machine load over heavy's start gate and stalls every other agent's queued job. GPU: RTX 5060 Ti 8 GB.

Prior work you must read before proposing: research/novel/r1/SUMMARY.md (survivors, kill list and the lesson), the folder list of research/novel/r1 and research/novel/r2 (read any folder that touches your wall). Do not re-propose a killed idea unless you name the exact reason it died and show numerically why your version escapes it. The r1 lesson: headline gains came out 2-4x too high because the proposer tuned a parameter until the ledger closed while leaving out the energy channel the invention itself creates (driver power, converter loss, extra radiation, pump power, coil power). Put every such channel in the ledger.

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
          kind: { type: 'string', enum: ['concept', 'multiplier'], description: 'whole plant, or a change applied to the ARC bar' },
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
  model.py   runs in under a few minutes with .envs/sys/bin/python from the repo root, uses common/physics.py and common/ledger.py (sys.path insert of research/invent/common), prints the key physics numbers and the ledger report at a nominal, a pessimistic and an optimistic point.
  README.md  the mechanism; the physics chain step by step with numbers; a table of every input with its citation and tag; the ledger result and which load or channel dominates; the sensitivity (which single assumption moves it below the bar); the decisive uncertainty; the cheapest experiment that would settle it (real lab, rough cost); an honest label (credible / speculative / fails).

research/invent/rejected/${w.id}.md  a table of further mechanisms for this wall that do not reach the bar, each row giving the mechanism, the calculation and the number that rules it out, with citations, written as a physics result like the READMEs.

Run every model.py and make sure the numbers in README.md are the ones it prints. A mechanism that fails the bar can still be delivered if it is the best on this wall and the README says it fails. Aim to finish within about 45 minutes of work. Return the structured result: one entry per mechanism folder, and the path of rejected.md.`

const refutePrompt = (w, mechs) => `${COMMON}
YOUR TASK: you are the refuter for wall ${w.id.toUpperCase()}, ${w.name}. You did not propose these. Your job is to kill them if they deserve it; your corrected numbers will stand over the proposer's.

Mechanisms to attack (folders under research/invent/):
${mechs.map(m => `- ${m.slug}: ${m.name}. ${m.one_line} Claimed Q_eng ${m.Q_eng} (${m.label}).`).join('\n')}

For each one: read README.md and model.py, run model.py, and then try to break it.
- Check each cited number against its source (search the web or the repo's research notes; a misquoted rate is a finding).
- Look for omitted energy channels the mechanism creates, double counting (r1's AFC died counting alpha power twice), parameters tuned to close the ledger, violated conservation laws or second-law sorting, instabilities that the 0-D model hides, engineering limits (wall loading, field, stress, heat flux, driver rep rate, lifetime).
- Recompute with your corrections in research/invent/<slug>/refute.py (it may import model.py) and write research/invent/<slug>/critique.md: each flaw with its effect on Q_eng, your corrected nominal and range, verdict, the decisive uncertainty and the cheapest experiment. Do not edit the proposer's files.

Verdicts: 'killed' if the corrected Q_eng (or gain as a multiplier on the ARC bar) is not material or a law is broken; 'speculative' if it beats or approaches the bar only on an unvalidated assumption; 'survives' only if it clears the bar (or gives a material multiplier) on measured or well-extrapolated physics. For every non-killed one, specify the deeper simulation that would test its decisive physics claim (Fokker-Planck for a distribution claim, orbit or particle code for a confinement claim, radiation transport for a photon claim), sized to run on this machine (16 GB RAM budget, 8 GB GPU, under an hour).`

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
