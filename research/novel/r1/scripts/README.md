# Round-1 calculation scripts

The Python each lens agent and its critic ran for the numbers in `../<lens>.md` and `../<lens>.critique.md`. Each folder is one agent's scratch directory, copied as it was (only `.py` files). `synth` is the synthesis lead's.

They were run with python3 and numpy (some with scipy). Paths inside a script that point at the agent's scratch directory (`$TMPDIR/...`) are where it wrote its own intermediate output; change them to run a script elsewhere.

These are working scripts, not a library: read them alongside the write-up whose numbers they produced.
