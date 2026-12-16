"""Run the track's src/bench_ntss_solver.py with the exchange fix (FIX=1) or as-is (FIX=0).
Usage: FIX=1 python bench_fixed.py OUT.json"""
import os, sys, types, runpy
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)
txt = open(os.path.join(SRC, "transport.py")).read()
fix = os.environ.get("FIX", "1") == "1"
Tm = types.ModuleType("transport"); Tm.__file__ = os.path.join(SRC, "transport.py")
exec(compile(txt.replace("pe_nx = pe + pei", "pe_nx = pe") if fix else txt, "transport", "exec"), Tm.__dict__)
sys.modules["transport"] = Tm
out = os.path.abspath(sys.argv[1])
os.chdir(SRC)
sys.argv = ["bench_ntss_solver.py", out]
runpy.run_path("bench_ntss_solver.py", run_name="__main__")
