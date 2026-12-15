#!/usr/bin/env python3
"""Apply the round-2 physics switches to an MCTrans++ checkout (commit 32bcd23).

All switches are read from environment variables and default OFF, so with an
unset environment the patched binary reproduces upstream output byte for byte
(checked by run.sh: results/benchmark_patch_identity.json).

  MCT_REACTIVITY=BH      Bosch & Hale 1992 reactivities (DT; DD neutron branch)
  MCT_FUEL_FRACTION=f    n_D = n_T = f n_i / 2  (impurity dilution of fuel)
  MCT_PICKUP_HEATING=1   add (1/2) m u^2 per replacement ion to ion heating
  MCT_RECOMB_EION_KEV=E  add impurity recombination (free-bound) radiation, NRL Formulary
                         (1994) eq. 33 over eq. 30: P_r / P_Br = E / T_e for the impurity's
                         share (Z_eff - f) / Z_eff of sum Z^2 N(Z); E = ionization energy of the
                         recombined state (hydrogenic 13.6 eV Z^2). Line radiation is NOT added.
                         (added after the review; section 2, own marker)
Usage: patch_mctrans.py <checkout_dir>   (idempotent; each section has its own marker)
"""
import sys, os

root = sys.argv[1]
fy = os.path.join(root, 'FusionYield.cpp')
mp = os.path.join(root, 'MirrorPlasma.cpp')


def section1():
    s = open(fy).read()
    if '[r2 patch]' in s:
        print('section 1 already patched')
        return
    s = s.replace('#include <cmath>\n', '''#include <cmath>
#include <cstdlib>
#include <string>

// [r2 patch] Optional physics switches read from the environment (default off).
static bool UseBoschHale() {
	const char* v = std::getenv( "MCT_REACTIVITY" );
	return v && std::string( v ) == "BH";
}
static double FuelFraction() {
	const char* v = std::getenv( "MCT_FUEL_FRACTION" );
	return v ? std::atof( v ) : 1.0;
}
// Bosch & Hale, Nucl. Fusion 32 (1992) 611; T in keV, result in cm^3/s
static double BoschHale( double T, double BG, double mrc2, double C1, double C2, double C3, double C4, double C5, double C6, double C7 ) {
	double theta = T / ( 1.0 - T * ( C2 + T * ( C4 + T * C6 ) ) / ( 1.0 + T * ( C3 + T * ( C5 + T * C7 ) ) ) );
	double xi = ::pow( BG * BG / ( 4.0 * theta ), 1.0/3.0 );
	return C1 * theta * ::sqrt( xi / ( mrc2 * T * T * T ) ) * ::exp( -3.0 * xi );
}
''', 1)
    old_dt = '	return 3.68e-12 * ::pow( Ti, -2./3. ) * ::exp( -19.94 * ::pow( Ti, -1./3. ) );'
    old_dd = '	return 2.33e-14 * ::pow( Ti, -2./3. ) * ::exp( -18.76 * ::pow( Ti, -1./3. ) );'
    assert old_dt in s and old_dd in s
    s = s.replace(old_dt, '''	if ( UseBoschHale() )
		return BoschHale( Ti, 34.3827, 1124656.0, 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5 );
''' + old_dt)
    s = s.replace(old_dd, '''	if ( UseBoschHale() ) // D(d,n)3He branch only: this function feeds the neutron rate
		return BoschHale( Ti, 31.3970, 937814.0, 5.43360e-12, 5.85778e-3, 7.68222e-3, 0.0, -2.964e-6, 0.0, 0.0 );
''' + old_dd)
    for sp in ('nD_cc', 'nT_cc'):
        o = f'double {sp} = .5 * IonDensity * 1e14;'
        assert s.count(o) == 2, sp
        s = s.replace(o, f'double {sp} = .5 * FuelFraction() * IonDensity * 1e14;')
    o = '	double nD_cc = IonDensity * 1e14;'
    assert s.count(o) == 1
    s = s.replace(o, '	double nD_cc = FuelFraction() * IonDensity * 1e14;')
    open(fy, 'w').write(s)

    s = open(mp).read()
    old = '''	double Heating = ViscousHeating();

	return Heating - IonToElectronHeatTransfer();'''
    assert old in s
    s = s.replace(old, '''	double Heating = ViscousHeating();

	// [r2 patch] MCT_PICKUP_HEATING=1: each replacement ion is born at rest in the lab
	// frame, so in the rotating frame it gyrates at speed u and adds (1/2) m u^2 of ion heat.
	const char* pickup = std::getenv( "MCT_PICKUP_HEATING" );
	if ( pickup && std::string( pickup ) == "1" ) {
		double u = MachNumber * SoundSpeed();
		double IonMass = IonSpecies.Mass * ProtonMass;
		double ReplacementRate = ParallelIonParticleLoss() + ClassicalIonParticleLosses() + CXLossRate(); // m^-3 s^-1
		Heating += 0.5 * IonMass * u * u * ReplacementRate;
	}

	return Heating - IonToElectronHeatTransfer();''')
    s = s.replace('#include <iostream>\n', '#include <iostream>\n#include <cstdlib>\n#include <string>\n', 1)
    open(mp, 'w').write(s)


def section2():
    """[r2 patch: recomb] impurity recombination radiation (MCT_RECOMB_EION_KEV)."""
    s = open(mp).read()
    if '[r2 patch: recomb]' in s:
        print('section 2 already patched')
        return
    old = '	return 169 * ::sqrt( 1000 * ElectronTemperature ) * Zeff * ElectronDensity * ElectronDensity;'
    assert s.count(old) == 1
    s = s.replace(old, '''	double Brems = 169 * ::sqrt( 1000 * ElectronTemperature ) * Zeff * ElectronDensity * ElectronDensity;
	// [r2 patch: recomb] MCT_RECOMB_EION_KEV=E adds free-bound radiation of the impurity
	// (NRL formulary eq. 33 / eq. 30 = E/T_e for the impurity share of sum Z^2 N).
	const char* recomb = std::getenv( "MCT_RECOMB_EION_KEV" );
	if ( recomb && Zeff > 0.0 ) {
		const char* ff = std::getenv( "MCT_FUEL_FRACTION" );
		double f = ff ? std::atof( ff ) : 1.0;
		double share = ( Zeff - f ) / Zeff;
		if ( share > 0.0 && ElectronTemperature > 0.0 )
			Brems *= 1.0 + share * std::atof( recomb ) / ElectronTemperature;
	}
	return Brems;''')
    if '#include <cstdlib>' not in s:
        s = s.replace('#include <iostream>\n', '#include <iostream>\n#include <cstdlib>\n#include <string>\n', 1)
    open(mp, 'w').write(s)


section1()
section2()
print('patched', root)
