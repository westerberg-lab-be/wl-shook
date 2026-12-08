"""The §8.4 benches again, with the manufacturers' own models where they exist (fab-prep Task 9).

SIMULATED, NOT MEASURED.

    simulate(bench, real=(...), **scenario) -> {net: array, ..., "time": array}

Every bench starts as the text hardware/spice/run.py generates for the same `bench` and
`scenario` (so it comes from the exported netlist and npf_budget exactly as the behavioural
benches do), and then has named parts swapped for the makers' models:

  real = ("ltc4412",)   the LTC4412HV is ADI's LTspice model (LTC4412.sub, encrypted) -> LTspice
  real = ("ltc1966",)   the three LTC1966s are ADI's LTspice model (LTC1966.lib)       -> LTspice
  real = ("tlv",)       both TLV7032 channels are TI's TLV7031 PSpice model and the TLV7041 is
                        TI's TLV7041 PSpice model                                         -> ngspice
  real = ()             the behavioural bench, run in LTspice (`sim="ltspice"`) as a check
                        that the conversion itself moves nothing

ADI's models run only in LTspice; TI's run in ngspice (`set ngbehavior=ps`). Everything not
swapped stays the behavioural model of hardware/spice/models.lib. Benches and results are
cached in hardware/spice/real/out/ (git-ignored) under the hash of the bench text and of every
model file it loads.

Scenario keywords: run.py's, plus
  pack_pwl     [(t, V), ...]: the pack's EMF as a PWL (replaces v_out_pack/v_in_pack's source)
  motion_from  seconds: the motion_g sine starts at this time (swap_step)
  motion_axes  "xyz" (default) or e.g. "x": the axes that move (swap_step)
  vsat         the behavioural LP2951's VSAT in place of run.py's (a dropout sensitivity run)
  relaxed      True: ngspice at RELAXED tolerances (always, with real=("tlv",))
  options      extra simulator options, one string placed before .tran (e.g. LTspice
               "gminsteps=0" or ".options maxstep=1u"); a line not starting with "." gets
               ".options " put in front
"""
from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hardware.spice import run as R  # noqa: E402
from hardware.spice.real import ltspice  # noqa: E402
from hardware.spice.real.models import locate, namespaced  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
NGSPICE = shutil.which("ngspice")
_EXTRA = ("pack_pwl", "motion_from", "motion_axes", "vsat", "relaxed", "options")
#: TI's comparator models switch by IF() expressions and stop ngspice ("timestep too small")
#: at run.py's tolerances the moment a comparator flips; these complete. Every comparison
#: against a TI-model run is made against the behavioural bench at the same tolerances.
RELAXED = ".options reltol=1e-3 abstol=1e-9 vntol=1e-6"
_MEMO: dict[str, dict[str, np.ndarray]] = {}


def needs(real: tuple[str, ...]) -> tuple[bool, str]:
    """(True, '') if every model and simulator `real` needs is present, else (False, why)."""
    parts = {"ltc4412": ["LTC4412HV"], "ltc1966": ["LTC1966"], "tlv": ["TLV7032", "TLV7041"]}
    if any(r in ("ltc4412", "ltc1966") for r in real):
        ok, why = ltspice.available()
        if not ok:
            return False, why
    if "tlv" in real and NGSPICE is None:
        return False, "ngspice not installed"
    for r in real:
        for p in parts[r]:
            path, why = locate(p)
            if path is None:
                return False, why
    return True, ""


def simulator(real: tuple[str, ...]) -> str:
    lt = {"ltc4412", "ltc1966"} & set(real)
    if lt and "tlv" in real:
        raise ValueError("ADI's models run in LTspice and TI's in ngspice: not in one bench")
    return "ltspice" if lt else "ngspice"


# ---------------------------------------------------------------------------------------------
# Text transforms on run.py's bench
# ---------------------------------------------------------------------------------------------
def _scenario_extras(text: str, extra: dict) -> str:
    if extra.get("pack_pwl"):
        lines, out, skip = text.split("\n"), [], False
        for line in lines:
            if line.startswith("Vpack pk_e 0 "):
                out.append(f"Vpack pk_e 0 {R._pwl(extra['pack_pwl'])}")
                skip = True
                continue
            if skip and line.startswith("+"):
                continue
            skip = False
            out.append(line)
        assert any(l.startswith("Vpack pk_e 0 ") for l in lines), "no pack source"
        text = "\n".join(out)
    axes = extra.get("motion_axes", "xyz")
    for ax in "XYZ":
        pat = re.compile(rf"(?m)^Vacc_{ax} accel_{ax} 0 SIN\(0 (\S+) (\S+)\)$")
        if ax.lower() not in axes:
            text = pat.sub(f"Vacc_{ax} accel_{ax} 0 0  ; axis still", text)
        elif extra.get("motion_from"):
            text = pat.sub(rf"Vacc_{ax} accel_{ax} 0 SIN(0 \1 \2 {extra['motion_from']})", text)
    if extra.get("relaxed"):
        text = text.replace("\n.tran ", "\n" + RELAXED + "\n.tran ", 1)
    if extra.get("options"):
        opt = extra["options"] if extra["options"].startswith(".") else ".options " + extra["options"]
        text = text.replace("\n.tran ", "\n" + opt + "\n.tran ", 1)
    if extra.get("vsat") is not None:
        text, n = re.subn(r"VSAT=\S+", f"VSAT={extra['vsat']:.6g}", text)
        assert n == 1, "no LP2951 VSAT in this bench"
    return text


def _swap_tlv(text: str) -> tuple[str, list[str]]:
    """TLV7032 channels -> TLV7031, TLV7041_CH -> TLV7041 (TI pin orders)."""
    n_a = n_b = 0

    def ch(m):
        nonlocal n_a
        n_a += 1
        inst, inp, inn, out, vcc, vee = m.groups()
        return f"{inst} {inp} {inn} {vcc} {vee} {out} TLV7031  ; TI SLVMDG0 (was TLV7032_CH)"

    def od(m):
        nonlocal n_b
        n_b += 1
        inst, inp, inn, out, vcc, vee = m.groups()
        return f"{inst} {inp} {inn} {out} {vcc} {vee} TLV7041  ; TI SLVMDD6 (was TLV7041_CH)"

    text = re.sub(r"(?m)^(X\S+) (\S+) (\S+) (\S+) (\S+) (\S+) TLV7032_CH PARAMS:.*$", ch, text)
    text = re.sub(r"(?m)^(X\S+) (\S+) (\S+) (\S+) (\S+) (\S+) TLV7041_CH PARAMS:.*$", od, text)
    assert n_a == 2 and n_b == 1, (n_a, n_b)
    libs = [namespaced("TLV7032", OUT).name, namespaced("TLV7041", OUT).name]
    inc = "".join(f".include {l}\n" for l in libs)
    return text.replace(".include models.lib\n", ".include models.lib\n" + inc, 1), libs


def _to_ltspice(text: str, real: tuple[str, ...], save: list[str], bench: str) -> tuple[str, list[Path]]:
    """run.py's ngspice bench -> an LTspice netlist with the ADI models swapped in."""
    used: list[Path] = []
    text = re.sub(r"(?ms)^\.control$.*?^\.endc$\n", "", text)
    text = text.replace(".include models.lib", ".include models_lt.lib")
    text = re.sub(r"V\((X\w+)\.mid\)", r"V(\1:mid)", text)       # LTspice hierarchy separator
    # LTspice refuses a node whose only DC path is a behavioural current; the TS12A12511 COM
    # node is one when the switch is between states. 10 Tohm adds 0.3 pA at 3 V (ILEAK 50 nA).
    text = re.sub(r"(?m)^(X(\S+) (\S+) \S+ \S+ \S+ TS12A12511)$", r"\1\nR\2_dc \3 0 1e13", text)
    if "ltc4412" in real:
        p, _ = locate("LTC4412HV")
        used.append(p)
        pat = re.compile(r"(?m)^X(\S+) (\S+) (\S+) (\S+) (\S+) LTC4412HV(?:_NOJ)?$")
        m = pat.search(text)
        assert m, "no LTC4412HV in this bench"
        u, vin, sense, gate, gnd = m.groups()
        repl = (
            f"X{u} {vin} {gnd} {gnd} {u}_STAT {gate} {sense} LTC4412  ; ADI LTC4412.sub "
            f"(Vin GND CTL STAT Gate Sense; CTL tied to GND as on the board)\n"
            f"R{u}_stat {u}_STAT {gnd} 100Meg  ; STAT is unconnected on the board\n"
            f'.lib "{ltspice.win_path(p)}"  ; sha256-checked by models.locate()')
        text = pat.sub(lambda _m: repl, text)   # a function: the Windows path's backslashes stay literal
    if "ltc1966" in real:
        p, _ = locate("LTC1966")
        used.append(p)
        pat = re.compile(r"(?m)^X(\S+) (\S+) (\S+) (\S+) LTC1966 PARAMS: CAVE=(\S+)$")
        n = len(pat.findall(text))
        assert n == 3, f"{n} LTC1966s in this bench"
        text = pat.sub(
            r"X\1 0 \2 \3 0 \4 0 P5V5 LTC1966  ; ADI LTC1966.lib (GND In1 In2 Vss Vout OutRtn Vdd)"
            r"\nC\1_ave \4 0 \5  ; C_AVE from the netlist", text)
        text = text.replace(".include models_lt.lib", f'.include models_lt.lib\n.lib "{ltspice.win_path(p)}"', 1)
    # the parts not swapped keep their behavioural models, renamed in models_lt.lib
    text = re.sub(r"(?m) LTC4412HV$", " LTC4412HV_BEH", text)
    text = re.sub(r"(?m) LTC1966 PARAMS:", " LTC1966_BEH PARAMS:", text)
    vec =[f"V({R.safe(n)})" for n in save] + (["I(Vpack)"] if bench == "power_path" else [])
    text = text.replace("\n.tran ", "\n.options numdgt=15 plotwinsize=0\n.save " + " ".join(vec)
                        + "\n.tran ", 1)
    return text, used


def _models_lt() -> str:
    """models.lib for LTspice: the behavioural LTC4412HV / LTC1966 renamed so that ADI's
    subcircuits of the same name are the ones found."""
    return re.sub(r"\b(LTC4412HV|LTC1966)\b", r"\1_BEH", R.MODELS.read_text())


# ---------------------------------------------------------------------------------------------
# Running
# ---------------------------------------------------------------------------------------------
def generate(bench: str, real: tuple[str, ...] = (), sim: str | None = None, **scenario):
    extra = {k: scenario.pop(k) for k in list(scenario) if k in _EXTRA}
    sim = sim or simulator(real)
    if "tlv" in real:
        extra["relaxed"] = True
    text, save = R.generate(bench, **scenario)
    text = _scenario_extras(text, extra)
    deps = [R.MODELS.read_text()]
    if "tlv" in real:
        assert sim == "ngspice"
        text, libs = _swap_tlv(text)
        deps += [(OUT / l).read_text() for l in libs]
    if sim == "ltspice":
        text, used = _to_ltspice(text, real, save, bench)
        deps += [hashlib.sha256(p.read_bytes()).hexdigest() for p in used] + [_models_lt()]
    return text, save, sim, deps


def simulate(bench: str, real: tuple[str, ...] = (), sim: str | None = None, **scenario):
    text, save, sim, deps = generate(bench, real, sim, **scenario)
    key = hashlib.sha256((sim + text + "".join(deps)).encode()).hexdigest()[:16]
    if key in _MEMO:
        return _MEMO[key]
    OUT.mkdir(exist_ok=True)
    stem = OUT / f"{bench}-{sim}-{key}"
    npz = stem.with_suffix(".npz")
    if not npz.exists():
        if sim == "ltspice":
            (OUT / "models_lt.lib").write_text(_models_lt())
            net = stem.with_suffix(".net")
            net.write_text(text)
            _, tr, _ = ltspice.run(net)
            out = {"time": tr["time"]}
            for n in save:
                out[n] = tr[f"V({R.safe(n).lower()})"] if R.safe(n) != "0" else 0 * tr["time"]
            if bench == "power_path":
                out["I(pack)"] = -tr["I(Vpack)"]
            net.with_suffix(".raw").unlink()           # the .npz keeps what is read
        else:
            out = _run_ngspice(stem, text, save, bench)
        np.savez_compressed(npz, **out)
    with np.load(npz) as z:
        out = {k: z[k] for k in z.files}
    _MEMO[key] = out
    return out


def _run_ngspice(stem: Path, text: str, save: list[str], bench: str) -> dict[str, np.ndarray]:
    if NGSPICE is None:
        raise RuntimeError("ngspice not found on PATH")
    shutil.copyfile(R.MODELS, OUT / R.MODELS.name)
    # PSpice compatibility for the included TI libraries only ("ps", not "psa"): the netlist and
    # models.lib parse exactly as they do for run.py.
    (OUT / ".spiceinit").write_text("set ngbehavior=ps\n")
    dat = stem.with_suffix(".dat")
    cir = stem.with_suffix(".cir")
    cir.write_text(text.replace("{outfile}", dat.name))
    proc = subprocess.run([NGSPICE, "-b", cir.name], cwd=OUT, capture_output=True, text=True)
    if proc.returncode != 0 or not dat.exists():
        raise RuntimeError(f"ngspice failed on {cir}:\n{proc.stdout[-3000:]}\n{proc.stderr[-3000:]}")
    raw = np.loadtxt(dat, skiprows=1)
    t_stop = float(re.search(r"(?m)^\.tran \S+ (\S+)", text).group(1))
    if raw[-1, 0] < t_stop * (1 - 1e-6):
        raise RuntimeError(f"ngspice stopped at {raw[-1, 0]:.6g} s of {t_stop:g} s on {cir}:\n"
                           f"{proc.stdout[-2000:]}")
    names = ["time"] + list(save) + (["I(pack)"] if bench == "power_path" else [])
    assert raw.shape[1] == len(names), (raw.shape, len(names))
    out = {n: raw[:, i] for i, n in enumerate(names)}
    if "I(pack)" in out:
        out["I(pack)"] = -out["I(pack)"]
    dat.unlink()
    return out


# ---------------------------------------------------------------------------------------------
# One LTC1966 channel on its own (fab-prep Task 9 (b)). ADI's model holds LTspice to steps of
# a fraction of a microsecond (its internal 160 pF || 1 kohm node), so the three-channel
# swap_step bench is out of reach (424 MB in its first minute); one channel for a few seconds
# is not. Every value comes from the netlist, found by the nets of the X-axis channel.
# ---------------------------------------------------------------------------------------------
def ltc1966_channel(real: bool, f_hz: float, amp_v: float, step_at: float | None = None,
                    cc_f: float | None = None, t_stop: float = 4.0, options: str | None = None,
                    axis: str = "X", maxstep: float | None = None) -> dict[str, np.ndarray]:
    """The `axis` channel from HP_<axis> to RMS_<axis>, in LTspice: a sine of `amp_v` at
    `f_hz` on HP_<axis> around the front end's 1.5 V (switched on at `step_at`, else from
    t = 0), into the netlist's coupling capacitor (or `cc_f`), the IN2 bias divider and its
    capacitor, and C_AVE. `real` selects ADI's LTC1966.lib, else the behavioural LTC1966 of
    models.lib. `maxstep` caps LTspice's time step (left to LTspice when None). Returns time,
    RMS (the converter output), RMSIN, BIAS."""
    d = R.Design.load()
    u = next(r for r in d.by_mpn("LTC1966CMS8#PBF") if d.fn(r, "IN1") == f"RMSIN_{axis}")
    in1, in2, out = d.fn(u, "IN1"), d.fn(u, "IN2"), d.fn(u, "V_{OUT}")
    hp = f"HP_{axis}"
    cc = cc_f if cc_f is not None else d.value_between(hp, in1, "C")
    r_top, r_bot = d.value_between("+5V5", in2), d.value_between(in2, "AGND")
    c_bias, c_ave = d.value_between(in2, "AGND", "C"), R.parse_value(d.value[d.averaging_cap(out)])
    vdd = R._ldo_params(d)["VSET"]
    gate = f"(time>{step_at:g})" if step_at is not None else "1"
    lines = [f"* {u} channel bench (fab-prep Task 9 (b)) -- SIMULATED, NOT MEASURED",
             f"Vdd vdd 0 {vdd:.6g}",
             f"Bhp hp 0 V=1.5+{amp_v:.6g}*sin(2*pi*{f_hz:g}*time)*{gate}",
             f"Ccc hp in1 {cc:.6g}", f"Rbt vdd bias {r_top:.6g}", f"Rbb bias 0 {r_bot:.6g}",
             f"Cbias bias 0 {c_bias:.6g}"]
    used: list[Path] = []
    if real:
        p, _ = locate("LTC1966")
        used.append(p)
        lines += [f"X{u} 0 in1 bias 0 out 0 vdd LTC1966  ; ADI LTC1966.lib (GND In1 In2 Vss Vout OutRtn Vdd)",
                  f"Cave out 0 {c_ave:.6g}", f'.lib "{ltspice.win_path(p)}"  ; sha256-checked by models.locate()']
    else:
        lines += [f"X{u} in1 bias out LTC1966_BEH PARAMS: CAVE={c_ave:.6g}", ".include models_lt.lib"]
    if options:
        lines.append(options if options.startswith(".") else ".options " + options)
    lines += [".options numdgt=15 plotwinsize=0", ".save V(out) V(in1) V(bias)",
              f".tran 0 {t_stop:g} 0" + (f" {maxstep:g}" if maxstep else ""), ".end"]
    text = "\n".join(lines) + "\n"
    deps = [hashlib.sha256(p.read_bytes()).hexdigest() for p in used] + [_models_lt()]
    key = hashlib.sha256((text + "".join(deps)).encode()).hexdigest()[:16]
    OUT.mkdir(exist_ok=True)
    stem = OUT / f"ltc1966-ltspice-{key}"
    npz = stem.with_suffix(".npz")
    if not npz.exists():
        (OUT / "models_lt.lib").write_text(_models_lt())
        net = stem.with_suffix(".net")
        net.write_text(text)
        _, tr, _ = ltspice.run(net)
        keep = {"time": tr["time"], "RMS": tr["V(out)"], "RMSIN": tr["V(in1)"], "BIAS": tr["V(bias)"]}
        net.with_suffix(".raw").unlink()
        np.savez_compressed(npz, **keep)
    with np.load(npz) as z:
        return {k: z[k] for k in z.files}
