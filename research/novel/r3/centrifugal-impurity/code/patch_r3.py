#!/usr/bin/env python3
"""Round-3 impurity switches for MCTrans++, applied on top of the round-2 patch.

Upstream MCTrans++ (commit 32bcd23) lets Z_eff change only the electrons (bremsstrahlung and the
electron Pastukhov rate). Its ions stay a pure plasma with n_i = n_e: impurities add nothing to ion
viscosity (the drive power), ion heat conduction, parallel ion scattering or ion-electron exchange.
These switches add those terms. All default OFF (checked: byte-identical output).

  MCT_ION_FRACTION=f   n_i = f n_e (fuel ions only); the fusion rate then uses n_i directly and the
                       electron collision time uses n_e
  MCT_S_VISC=S         multiplies the ion viscosity (n_i n_i self part) by S
  MCT_S_KAPPA=S        multiplies the ion perpendicular conduction by S
  MCT_S_PAR=S          Sigma_i in the parallel ion (Pastukhov) loss, used as the code uses Sigma_e
  MCT_S_EI=S           multiplies ion-electron heat exchange (sum n_j Z_j^2 m_i/m_j over n_e)
  MCT_S_CLASS=S        multiplies the ambipolar classical particle loss (Z_eff friction)
MCT_FUEL_FRACTION must still be set to f: the recombination term of the r2 patch reads it.
Usage: patch_r3.py <checkout_dir>
"""
import sys, os
root = sys.argv[1]
MARK = '[r3 patch]'


def edit(fn, subs):
    p = os.path.join(root, fn)
    s = open(p).read()
    if MARK in s:
        print(fn, 'already patched')
        return
    for a, b in subs:
        assert s.count(a) == 1, (fn, s.count(a), a)
        s = s.replace(a, b)
    open(p, 'w').write(s)
    print(fn, 'patched')


edit('FusionYield.cpp', [(
    '	const char* v = std::getenv( "MCT_FUEL_FRACTION" );',
    '	if ( std::getenv( "MCT_ION_FRACTION" ) ) return 1.0; // [r3 patch] n_i is already the fuel density\n'
    '	const char* v = std::getenv( "MCT_FUEL_FRACTION" );')])

edit('MirrorPlasma.cpp', [
    ('	IonDensity = ElectronDensity / IonSpecies.Charge; ',
     '	IonDensity = ElectronDensity / IonSpecies.Charge; \n'
     '	if ( std::getenv( "MCT_ION_FRACTION" ) ) IonDensity *= r3env( "MCT_ION_FRACTION" ); // [r3 patch]'),
    ('/ ( ::sqrt(2) * IonDensity * ReferenceDensity * ::pow( ZIon, 2 ) * ::pow( ElectronCharge, 4 ) * LogLambdaElectron() );',
     '/ ( ::sqrt(2) * ( IonDensity / r3env( "MCT_ION_FRACTION" ) ) * ReferenceDensity * ::pow( ZIon, 2 ) * ::pow( ElectronCharge, 4 ) * LogLambdaElectron() );'),
    ('	double tau_ii = IonCollisionTime();\n	double Sigma = 1.0;',
     '	double tau_ii = IonCollisionTime();\n	double Sigma = r3env( "MCT_S_PAR" );'),
    ('	return PerpFudgeFactor * ( 3.0 / 10.0 )', '	return r3env( "MCT_S_VISC" ) * PerpFudgeFactor * ( 3.0 / 10.0 )'),
    ('	double kappa_perp = 2.0 * IonDensity', '	double kappa_perp = r3env( "MCT_S_KAPPA" ) * 2.0 * IonDensity'),
    ('	return EnergyDensity / CollisionalTemperatureEquilibrationTime();',
     '	return r3env( "MCT_S_EI" ) * EnergyDensity / CollisionalTemperatureEquilibrationTime();'),
    ('	return ( D * ( ( 1.0 + IonTemperature', '	return r3env( "MCT_S_CLASS" ) * ( D * ( ( 1.0 + IonTemperature'),
])
p = os.path.join(root, 'MirrorPlasma.cpp')
s = open(p).read()
if 'static double r3env' not in s:
    i = s.rindex('#include')
    i = s.index('\n', i) + 1
    s = s[:i] + '''#include <cstdlib>
// [r3 patch] multiplicative switch, 1 when unset
static double r3env( const char* name ) {
	const char* v = std::getenv( name );
	return v ? std::atof( v ) : 1.0;
}
''' + s[i:]
    open(p, 'w').write(s)
