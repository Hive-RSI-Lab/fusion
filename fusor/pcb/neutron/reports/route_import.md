route_auto rung 1 (Freerouting, HV classes excluded) finished: 233 nets, 36 left,
in 21 min. The job was then killed by memguard during a tower-wide memory
squeeze, before its own import. rung1.ses was imported with route_swig
import_ses + dedup_copper (1400 tracks), the last net (/RCX1) closed with
route_finish, GND poured on B.Cu (planes_gen), 5 dangling layout stubs removed,
silk_place + silk_fix. kicad-cli DRC: 0 violations, 0 unconnected, 0 parity.
