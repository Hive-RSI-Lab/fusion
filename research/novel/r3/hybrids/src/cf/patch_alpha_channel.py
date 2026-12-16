"""Idempotent patch: MCT_ALPHA_CHANNEL=eps removes a fraction eps of the confined alpha power from electron heating.
(The power taken out is credited to the rotation drive outside MCTrans++, in cf/model.py.)  Usage: patch_alpha_channel.py <checkout>"""
import sys
p = sys.argv[1] + '/AlphaHeating.cpp'
s = open(p).read()
if 'MCT_ALPHA_CHANNEL' not in s:
    a = "double MirrorPlasma::AlphaHeating() const\n{"
    assert s.count(a) == 1
    s = s.replace('#include <cmath>\n', '#include <cmath>\n#include <cstdlib>\n', 1)
    i = s.index(a)
    j = s.index("return GrossHeatingRate * ( 1.0 - LossFraction );", i)
    new = ('const char* chan = std::getenv( "MCT_ALPHA_CHANNEL" );\n'
           '\tdouble keep = chan ? 1.0 - std::atof( chan ) : 1.0;\n'
           '\treturn GrossHeatingRate * ( 1.0 - LossFraction ) * keep;')
    s = s[:j] + new + s[j + len("return GrossHeatingRate * ( 1.0 - LossFraction );"):]
    open(p, 'w').write(s)
print('patched' if 'MCT_ALPHA_CHANNEL' in s else 'failed')
