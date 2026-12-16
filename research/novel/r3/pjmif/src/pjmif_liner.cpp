//! \file pjmif_liner.cpp
//! \brief Athena++ problem generator for the r3 PJMIF track.
//!
//! Units: length cm, time us, mass g.  velocity 1 = 10 km/s, pressure 1 = 1 Mbar,
//! energy density 1 = 1e5 J/cm^3, energy 1 = 1e5 J, power density 1 = 1e11 W/cm^3.
//! Geometry: spherical_polar (x1 = r, x2 = theta), 1-D or 2-D axisymmetric.
//!
//! problem/mode:
//!   shell  - 1-D spherical shell of liner gas moving inward (liner spreading, Sim S; 1-D benchmark)
//!   jets   - 2-D unit cell theta in [0, Delta] holding one cylindrical jet on the axis; the
//!            reflecting wall at theta = Delta stands in for the neighbouring jets (Sim A; benchmark)
//!   target - liner shell on a magnetised D-T target with burn, bremsstrahlung and a calibrated
//!            magnetised conduction loss (Sim B); optional Legendre seeds on shape, density, velocity
//!
//! Passive scalars: r0 = target (D-T) mass fraction, r1 = unburned D-T mass fraction (target mode).
//! Recorders write plain-text files named by problem/recfile.

#include <cmath>
#include <cstdio>
#include <string>
#include <vector>
#include <algorithm>

#include "../athena.hpp"
#include "../athena_arrays.hpp"
#include "../coordinates/coordinates.hpp"
#include "../eos/eos.hpp"
#include "../field/field.hpp"
#include "../hydro/hydro.hpp"
#include "../mesh/mesh.hpp"
#include "../parameter_input.hpp"
#include "../scalars/scalars.hpp"

namespace {
// physical constants (cgs-ish)
const Real AMU_G = 1.66054e-24;     // g
const Real EV_PER_PRHO_PER_AMU = 1.036427;  // T[eV] = 1.036427 * mbar[amu] * P/rho (code units)
const Real MBAR_DT = 1.2575;        // amu per particle, fully ionised D-T (2.515 amu ion + electron)
const Real MION_DT = 2.515;         // amu, mean D-T ion
const Real MPAIR_DT = 5.030;        // amu, D + T
const Real EALPHA_J = 3.52e6 * 1.602177e-19;
const Real EFUS_J = 17.59e6 * 1.602177e-19;

std::string mode, recfile;
Real gam;
Real rho_vac, p_vac;
// liner
Real rhoL, TL, mbarL, v0;
// shell / target geometry
Real R0, Lsh;
// jets
Real Rw, Lj, rj, Delta;
// target
Real RT, rhoT, TT, LL;
int seed_l_shape, seed_l_rho, seed_l_v;
Real seed_a_shape, seed_a_rho, seed_a_v, shape_norm;
Real f_alpha, tau0, rho0_tau, T0_tau, brem_on, tau_on;
// recorder
Real r_rec, rec_dt, next_rec, t_start, r_s;
Real peakPs = 0.0, peakPall = 0.0, tpeakPs = 0.0;
int nth_tot;
std::vector<Real> accM, accMt, accMt2, accI, accK, accPmax, thc, dOm;
FILE *fts = nullptr;
Real fuel0 = -1.0, etot0 = 0.0;
Real burned_g = 0.0;  // D-T mass burned (g), from the source term
Real peakP = 0.0, minReq = 1e30, maxTT = 0.0, peakPmean = 0.0;

Real Legendre(int l, Real x) {
  if (l <= 0) return 1.0;
  Real p0 = 1.0, p1 = x;
  for (int n = 2; n <= l; ++n) {
    Real p2 = ((2*n - 1)*x*p1 - (n - 1)*p0)/n;
    p0 = p1; p1 = p2;
  }
  return p1;
}

Real ShapeR(Real th) {  // target outer radius vs theta
  return RT*(1.0 + seed_a_shape*Legendre(seed_l_shape, std::cos(th)))/shape_norm;
}

// Bosch-Hale D-T <sigma v>, m^3/s, T in keV (valid 0.2-100 keV)
Real SigvDT(Real T) {
  T = std::min(std::max(T, 0.2), 100.0);
  const Real BG = 34.3827, mrc2 = 1124656.0;
  const Real C1 = 1.17302e-9, C2 = 1.51361e-2, C3 = 7.51886e-2, C4 = 4.60643e-3,
             C5 = 1.35e-2, C6 = -1.0675e-4, C7 = 1.366e-5;
  Real theta = T/(1.0 - T*(C2 + T*(C4 + T*C6))/(1.0 + T*(C3 + T*(C5 + T*C7))));
  Real xi = std::pow(BG*BG/(4.0*theta), 1.0/3.0);
  return C1*theta*std::sqrt(xi/(mrc2*T*T*T))*std::exp(-3.0*xi)*1e-6;
}

inline Real MbarMix(Real c) {  // amu per particle for target fraction c
  return 1.0/(c/MBAR_DT + (1.0 - c)/mbarL);
}

void BurnSource(MeshBlock *pmb, const Real time, const Real dt,
                const AthenaArray<Real> &prim, const AthenaArray<Real> &prim_scalar,
                const AthenaArray<Real> &bcc, AthenaArray<Real> &cons,
                AthenaArray<Real> &cons_scalar) {
  for (int k = pmb->ks; k <= pmb->ke; ++k)
  for (int j = pmb->js; j <= pmb->je; ++j)
  for (int i = pmb->is; i <= pmb->ie; ++i) {
    Real c = std::min(std::max(prim_scalar(0, k, j, i), 0.0), 1.0);
    if (c < 1e-3) continue;
    Real ff = std::min(std::max(prim_scalar(1, k, j, i), 0.0), c);
    Real rho = prim(IDN, k, j, i), p = prim(IPR, k, j, i);
    Real TeV = EV_PER_PRHO_PER_AMU*MbarMix(c)*p/rho;
    Real eth = c*p/(gam - 1.0);
    // energy above the liner temperature: losses never cool the target below TL
    Real eth_ex = eth*std::max(1.0 - TL/std::max(TeV, 1e-6), 0.0);
    // fusion (cm^-3 s^-1)
    Real nf = rho*ff/(MION_DT*AMU_G);
    Real rate = 0.25*nf*nf*SigvDT(TeV*1e-3)*1e6;
    Real palpha = f_alpha*rate*EALPHA_J/1e11;               // code power density
    Real dfuel = rate*MPAIR_DT*AMU_G*1e-6;                    // g/cm^3 per us
    // bremsstrahlung, Z = 1
    Real ne = rho*c/(MION_DT*AMU_G);
    Real pbr = brem_on*1.69e-32*ne*ne*std::sqrt(std::max(TeV, 1e-3))/1e11;
    // magnetised conduction loss: tau = tau0 (rho/rho0)^(-1/3) (T/T0)^(1/2)
    Real lam = (eth > 0.0) ? pbr/eth : 0.0;                   // 1/us
    if (tau_on > 0.0) {
      Real tau = tau0*std::pow(rho/rho0_tau, -1.0/3.0)*std::sqrt(std::max(TeV, TL)/T0_tau);
      lam += 1.0/tau;
    }
    // implicit (exponential) loss of the excess energy: unconditionally stable
    Real de = palpha*dt - eth_ex*(1.0 - std::exp(-lam*dt));
    cons(IEN, k, j, i) += de;
    Real ds = std::min(dfuel*dt, 0.5*rho*ff);
    cons_scalar(1, k, j, i) -= ds;
    // burned-mass ledger, counted once per step (final vl2 stage has dt == mesh dt)
    if (std::abs(dt - pmb->pmy_mesh->dt) <= 1e-9*dt) {
      Real dm = ds*pmb->pcoord->GetCellVolume(k, j, i);
#pragma omp atomic
      burned_g += dm;
    }
  }
}

void SetCell(MeshBlock *pmb, int k, int j, int i, Real rho, Real vr, Real vt, Real p,
             Real s0, Real s1) {
  Hydro *ph = pmb->phydro;
  ph->u(IDN, k, j, i) = rho;
  ph->u(IM1, k, j, i) = rho*vr;
  ph->u(IM2, k, j, i) = rho*vt;
  ph->u(IM3, k, j, i) = 0.0;
  ph->u(IEN, k, j, i) = p/(gam - 1.0) + 0.5*rho*(vr*vr + vt*vt);
  if (NSCALARS > 0) pmb->pscalars->s(0, k, j, i) = rho*s0;
  if (NSCALARS > 1) pmb->pscalars->s(1, k, j, i) = rho*s1;
}

inline Real PfromT(Real rho, Real TeV, Real mbar) {
  return rho*TeV/(EV_PER_PRHO_PER_AMU*mbar);
}
}  // namespace

void Mesh::InitUserMeshData(ParameterInput *pin) {
  mode = pin->GetString("problem", "mode");
  recfile = pin->GetOrAddString("problem", "recfile", "rec");
  gam = pin->GetReal("hydro", "gamma");
  rho_vac = pin->GetOrAddReal("problem", "rho_vac", 1e-9);
  p_vac = pin->GetOrAddReal("problem", "p_vac", 1e-12);
  rhoL = pin->GetOrAddReal("problem", "rhoL", 0.09);
  TL = pin->GetOrAddReal("problem", "TL", 1.5);
  mbarL = pin->GetOrAddReal("problem", "mbarL", 65.65);
  v0 = pin->GetOrAddReal("problem", "v0", 5.5);
  R0 = pin->GetOrAddReal("problem", "R0", 500.0);
  Lsh = pin->GetOrAddReal("problem", "Lsh", 1.0);
  Rw = pin->GetOrAddReal("problem", "Rw", 500.0);
  Lj = pin->GetOrAddReal("problem", "Lj", 10.0);
  rj = pin->GetOrAddReal("problem", "rj", 10.0);
  Delta = pin->GetOrAddReal("problem", "Delta", 0.1);
  RT = pin->GetOrAddReal("problem", "RT", 3.5);
  rhoT = pin->GetOrAddReal("problem", "rhoT", 6e-5);
  TT = pin->GetOrAddReal("problem", "TT", 100.0);
  LL = pin->GetOrAddReal("problem", "LL", 1.0);
  seed_l_shape = pin->GetOrAddInteger("problem", "seed_l_shape", 0);
  seed_a_shape = pin->GetOrAddReal("problem", "seed_a_shape", 0.0);
  seed_l_rho = pin->GetOrAddInteger("problem", "seed_l_rho", 0);
  seed_a_rho = pin->GetOrAddReal("problem", "seed_a_rho", 0.0);
  seed_l_v = pin->GetOrAddInteger("problem", "seed_l_v", 0);
  seed_a_v = pin->GetOrAddReal("problem", "seed_a_v", 0.0);
  f_alpha = pin->GetOrAddReal("problem", "f_alpha", 1.0);
  tau0 = pin->GetOrAddReal("problem", "tau0", 1.0);
  rho0_tau = pin->GetOrAddReal("problem", "rho0_tau", 6e-5);
  T0_tau = pin->GetOrAddReal("problem", "T0_tau", 100.0);
  brem_on = pin->GetOrAddReal("problem", "brem_on", 1.0);
  tau_on = pin->GetOrAddReal("problem", "tau_on", 1.0);
  r_rec = pin->GetOrAddReal("problem", "r_rec", 3.5);
  rec_dt = pin->GetOrAddReal("problem", "rec_dt", 0.05);
  r_s = pin->GetOrAddReal("problem", "r_s", 2.0);
  t_start = time;
  next_rec = time;
  // volume-preserving normalisation of the shape seed
  {
    int nq = 4000; Real s = 0.0;
    for (int q = 0; q < nq; ++q) {
      Real th = (q + 0.5)*PI/nq;
      Real f = 1.0 + seed_a_shape*Legendre(seed_l_shape, std::cos(th));
      s += f*f*f*std::sin(th)*(PI/nq);
    }
    shape_norm = std::cbrt(s/2.0);
  }
  if (mode == "target") EnrollUserExplicitSourceFunction(BurnSource);
  nth_tot = mesh_size.nx2;
  accM.assign(nth_tot, 0.0); accMt.assign(nth_tot, 0.0); accMt2.assign(nth_tot, 0.0);
  accI.assign(nth_tot, 0.0); accK.assign(nth_tot, 0.0); accPmax.assign(nth_tot, 0.0);
  thc.assign(nth_tot, 0.0); dOm.assign(nth_tot, 0.0);
  for (int j = 0; j < nth_tot; ++j) {
    Real a = mesh_size.x2min + (mesh_size.x2max - mesh_size.x2min)*j/nth_tot;
    Real b = mesh_size.x2min + (mesh_size.x2max - mesh_size.x2min)*(j + 1)/nth_tot;
    thc[j] = 0.5*(a + b);
    dOm[j] = std::cos(a) - std::cos(b);
  }
  fts = std::fopen((recfile + "_ts.txt").c_str(), "w");
  if (mode == "target")
    std::fprintf(fts, "# t_us Yfus_MJ Vt_cm3 Req_cm Tmean_eV Pmax_Mbar Pmean_Mbar rms_dR_over_R a1 a2 a3 a4 a6 a8 Etot_MJ\n");
  else
    std::fprintf(fts, "# t_us Pram_mean Pram_min Pram_max Pram_rms_rel mdot_mean rbar_mass dr_rms_mass edge_frac Etot_MJ Pavg_rs_Mbar Pmax_Mbar\n");
}

void MeshBlock::ProblemGenerator(ParameterInput *pin) {
  const int ns = 6;  // sub-samples per direction
  Real pvacL = p_vac;
  for (int k = ks; k <= ke; ++k)
  for (int j = js; j <= je; ++j)
  for (int i = is; i <= ie; ++i) {
    Real sr = 0, smr = 0, smt = 0, sp = 0, s0 = 0, s1 = 0, wsum = 0;
    for (int a = 0; a < ns; ++a)
    for (int b = 0; b < ns; ++b) {
      Real r = pcoord->x1f(i) + (a + 0.5)*(pcoord->x1f(i + 1) - pcoord->x1f(i))/ns;
      Real th = pcoord->x2f(j) + (b + 0.5)*(pcoord->x2f(j + 1) - pcoord->x2f(j))/ns;
      Real w = r*r*std::sin(th);
      Real rho = rho_vac, vr = 0, vt = 0, p = pvacL, c0 = 0, c1 = 0;
      if (mode == "shell") {
        if (r >= R0 && r <= R0 + Lsh) {
          rho = rhoL; vr = -v0; p = PfromT(rhoL, TL, mbarL);
        }
      } else if (mode == "jets") {
        Real z = r*std::cos(th), x = r*std::sin(th);
        if (x <= rj && z >= Rw && z <= Rw + Lj) {
          rho = rhoL; p = PfromT(rhoL, TL, mbarL);
          vr = -v0*std::cos(th); vt = v0*std::sin(th);
        }
      } else {  // target
        Real Rs = ShapeR(th);
        Real dm = (std::pow(RT + LL, 3) - RT*RT*RT);  // 3 x liner mass per sr / rhoL
        Real Ro = std::cbrt(Rs*Rs*Rs + dm);
        Real modr = 1.0 + seed_a_rho*Legendre(seed_l_rho, std::cos(th));
        Real modv = 1.0 + seed_a_v*Legendre(seed_l_v, std::cos(th));
        if (r < Rs) {
          rho = rhoT; p = PfromT(rhoT, TT, MBAR_DT); c0 = 1.0; c1 = 1.0;
        } else if (r <= Ro) {
          rho = rhoL*modr; vr = -v0*modv; p = PfromT(rhoL, TL, mbarL);
        } else {
          p = PfromT(rho_vac, TL, mbarL);
        }
      }
      sr += w*rho; smr += w*rho*vr; smt += w*rho*vt; sp += w*p;
      s0 += w*rho*c0; s1 += w*rho*c1; wsum += w;
    }
    Real rho = sr/wsum;
    SetCell(this, k, j, i, rho, smr/sr, smt/sr, sp/wsum, s0/sr, s1/sr);
  }
}

void Mesh::UserWorkInLoop() {
  Real t = time + dt;
  bool dorec = (t >= next_rec);
  if (mode != "target") {
    // flux recorder through r_rec, per theta
    std::vector<Real> pram(nth_tot, 0.0), mdot(nth_tot, 0.0);
    std::vector<int> have(nth_tot, 0);
    Real msum = 0, mr = 0, mr2 = 0, medge = 0, etot = 0, pvs = 0, vs = 0, pall = 0;
    for (int b = 0; b < nblocal; ++b) {
      MeshBlock *pmb = my_blocks(b);
      Coordinates *pc = pmb->pcoord;
      AthenaArray<Real> &w = pmb->phydro->w;
      int joff = static_cast<int>(pmb->loc.lx2)*pmb->block_size.nx2;
      int k = pmb->ks;
      for (int j = pmb->js; j <= pmb->je; ++j) {
        int jg = joff + (j - pmb->js);
        for (int i = pmb->is; i <= pmb->ie; ++i) {
          Real vol = pc->GetCellVolume(k, j, i);
          Real rho = w(IDN, k, j, i);
          Real vr = w(IVX, k, j, i), vt = w(IVY, k, j, i);
          if (pc->x1v(i) < r_s) { pvs += w(IPR, k, j, i)*vol; vs += vol; }
          pall = std::max(pall, w(IPR, k, j, i));
          if (dorec) {
            Real m = (rho > 10.0*rho_vac) ? rho*vol : 0.0;
            msum += m; mr += m*pc->x1v(i); mr2 += m*pc->x1v(i)*pc->x1v(i);
            if (pc->x2v(j) > 0.85*mesh_size.x2max) medge += m;
            etot += pmb->phydro->u(IEN, k, j, i)*vol;
          }
          if (pc->x1f(i) <= r_rec && r_rec < pc->x1f(i + 1)) {
            Real p = w(IPR, k, j, i);
            Real in = std::max(-vr, 0.0);
            Real f = rho*in;
            Real pr = rho*vr*vr + p;
            if (rho < 10.0*rho_vac) { f = 0.0; pr = p; }
            accM[jg] += f*dt; accMt[jg] += f*t*dt; accMt2[jg] += f*t*t*dt;
            accI[jg] += (vr < 0 ? pr : 0.0)*dt;
            accK[jg] += 0.5*rho*(vr*vr + vt*vt)*f/std::max(rho, 1e-30)*dt;
            accPmax[jg] = std::max(accPmax[jg], (vr < 0 ? pr : 0.0));
            pram[jg] = (vr < 0 ? pr : 0.0); mdot[jg] = f; have[jg] = 1;
          }
        }
      }
    }
    Real pavs = (vs > 0) ? pvs/vs : 0.0;
    if (pavs > peakPs) { peakPs = pavs; tpeakPs = t; }
    peakPall = std::max(peakPall, pall);
    if (dorec) {
      Real om = 0, pm = 0, pmn = 1e300, pmx = 0, p2 = 0, md = 0;
      for (int j = 0; j < nth_tot; ++j) {
        om += dOm[j]; pm += pram[j]*dOm[j]; md += mdot[j]*dOm[j];
        pmn = std::min(pmn, pram[j]); pmx = std::max(pmx, pram[j]);
      }
      pm /= om; md /= om;
      for (int j = 0; j < nth_tot; ++j) p2 += (pram[j] - pm)*(pram[j] - pm)*dOm[j];
      Real prms = (pm > 0) ? std::sqrt(p2/om)/pm : 0.0;
      Real rb = (msum > 0) ? mr/msum : 0.0;
      Real drr = (msum > 0) ? std::sqrt(std::max(mr2/msum - rb*rb, 0.0)) : 0.0;
      std::fprintf(fts, "%.6e %.6e %.6e %.6e %.6e %.6e %.6e %.6e %.6e %.6e %.6e %.6e\n", t, pm, pmn, pmx,
                   prms, md, rb, drr, (msum > 0 ? medge/msum : 0.0), etot*0.1, pavs, pall);
      std::fflush(fts);
      next_rec += rec_dt;
    }
  } else {
    // target recorder: yield from the fuel scalar, target volume, interface shape
    Real fuel = 0, vt = 0, tm = 0, mt = 0, pmax = 0, pmean = 0, etot = 0;
    std::vector<Real> rint(nth_tot, 0.0);
    for (int b = 0; b < nblocal; ++b) {
      MeshBlock *pmb = my_blocks(b);
      Coordinates *pc = pmb->pcoord;
      AthenaArray<Real> &w = pmb->phydro->w;
      AthenaArray<Real> &rs = pmb->pscalars->r;
      int joff = static_cast<int>(pmb->loc.lx2)*pmb->block_size.nx2;
      int k = pmb->ks;
      for (int j = pmb->js; j <= pmb->je; ++j) {
        int jg = joff + (j - pmb->js);
        for (int i = pmb->is; i <= pmb->ie; ++i) {
          Real vol = pc->GetCellVolume(k, j, i);
          Real rho = w(IDN, k, j, i), p = w(IPR, k, j, i);
          Real c = std::min(std::max(rs(0, k, j, i), 0.0), 1.0);
          fuel += rho*std::min(std::max(rs(1, k, j, i), 0.0), c)*vol;
          etot += pmb->phydro->u(IEN, k, j, i)*vol;
          if (c > 0.5) {
            vt += vol;
            Real TeV = EV_PER_PRHO_PER_AMU*MbarMix(c)*p/rho;
            tm += TeV*rho*vol; mt += rho*vol; pmean += p*vol;
            pmax = std::max(pmax, p);
            rint[jg] = std::max(rint[jg], pc->x1f(i + 1));
          }
        }
      }
    }
    if (fuel0 < 0) fuel0 = fuel;
    Real Y = burned_g*EFUS_J/(MPAIR_DT*AMU_G)*1e-6;  // MJ, integrated burn
    Real Req = std::cbrt(3.0*vt/(4.0*PI));
    Real Tm = (mt > 0) ? tm/mt : 0.0;
    Real Pm = (vt > 0) ? pmean/vt : 0.0;
    peakP = std::max(peakP, pmax);
    peakPmean = std::max(peakPmean, Pm);
    if (vt > 0) minReq = std::min(minReq, Req);
    maxTT = std::max(maxTT, Tm);
    if (dorec) {
      // Legendre moments of the interface radius (solid-angle weighted)
      Real om = 0, rb = 0;
      for (int j = 0; j < nth_tot; ++j) { om += dOm[j]; rb += rint[j]*dOm[j]; }
      rb /= om;
      Real r2 = 0;
      Real al[9] = {0};
      for (int j = 0; j < nth_tot; ++j) {
        Real d = rint[j] - rb;
        r2 += d*d*dOm[j];
        for (int l = 1; l <= 8; ++l)
          al[l] += (2*l + 1)/2.0*d*Legendre(l, std::cos(thc[j]))*dOm[j];
      }
      Real rms = (rb > 0) ? std::sqrt(r2/om)/rb : 0.0;
      std::fprintf(fts, "%.6e %.6e %.6e %.6e %.6e %.6e %.6e %.6e %.5e %.5e %.5e %.5e %.5e %.5e %.6e\n",
                   t, Y, vt, Req, Tm, pmax, Pm, rms, al[1]/std::max(rb, 1e-30),
                   al[2]/std::max(rb, 1e-30), al[3]/std::max(rb, 1e-30), al[4]/std::max(rb, 1e-30),
                   al[6]/std::max(rb, 1e-30), al[8]/std::max(rb, 1e-30), etot*0.1);
      std::fflush(fts);
      next_rec += rec_dt;
    }
  }
}

void Mesh::UserWorkAfterLoop(ParameterInput *pin) {
  if (fts) std::fclose(fts);
  FILE *f = std::fopen((recfile + "_final.txt").c_str(), "w");
  if (mode == "target") {
    std::fprintf(f, "minReq %.6e\npeakP %.6e\npeakPmean %.6e\nmaxTmean %.6e\nRT %.6e\n",
                 minReq, peakP, peakPmean, maxTT, RT);
  } else {
    std::fprintf(f, "# peakPavg_rs %.6e t_peak %.6e peakPmax %.6e r_s %.6e\n", peakPs, tpeakPs, peakPall, r_s);
    std::fprintf(f, "# theta dOmega M_area Mt Mt2 I_area K_area Pram_max\n");
    for (int j = 0; j < nth_tot; ++j)
      std::fprintf(f, "%.6e %.6e %.6e %.6e %.6e %.6e %.6e %.6e\n", thc[j], dOm[j], accM[j], accMt[j],
                   accMt2[j], accI[j], accK[j], accPmax[j]);
  }
  std::fclose(f);
}
