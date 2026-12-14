"""Prepare a 2 mm channel for the Re=500 water study using the validated Fluent journal.

Run Fluent from the generated directory. The postprocessor accepts the same dimensions
in mm, with bulk_x_mm as its last optional argument.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from mesh_rib import build, write_msh


def prepare(directory, template, pitch, height, width, left, bulk):
    """Dimensions are in mm. left is the rib's upstream face."""
    P, e, w, xr, H = (v*0.001 for v in (pitch, height, width, left, 2))
    xs, _, _, _ = build(P, e, w, xr, H)
    centres = [(a+b)/2 for a,b in zip(xs,xs[1:])]
    x = bulk*0.001
    if not centres[0] <= x <= centres[-1] or xr <= x <= xr+w:
        raise ValueError("Bulk station must be inside a full-height fluid section.")
    bracket = max(c for c in centres if c <= x), min(c for c in centres if c >= x)
    if any(xr <= c <= xr+w for c in bracket):
        raise ValueError("Bulk interpolation would use a column over the rib.")
    if directory.exists():
        raise FileExistsError(directory)
    flux = 10000*P/(P+2*e)
    journal = template.read_text().splitlines()
    # Preserve solver and report definitions. Replace the two geometry-specific settings.
    commands = [line for line in journal if not line.startswith(";")]
    def replace_command(prefix, replacement):
        matches = [i for i,line in enumerate(commands) if line.startswith(prefix)]
        if len(matches) != 1:
            raise ValueError(f"Expected one {prefix} command in template")
        commands[matches[0]] = replacement
    replace_command("/file/read-case ", '/file/read-case "rib.msh"')
    replace_command("/surface/line-surface midline ", f"/surface/line-surface midline {x:.12g} 0 {x:.12g} {H:.12g}")
    prefix = "/define/boundary-conditions/set/wall heated_wall "
    replace_command(prefix, prefix + f"() thermal-bc yes heat-flux heat-flux no {flux:.12g} q")
    replace_command("/solve/iterate 300", '\n'.join([
        '(define pressure-out (open-output-file "pressure_history.csv"))',
        '(format pressure-out "step,dpdx_Pa_m~%")',
        '(do ((i 1 (+ i 1))) ((> i 300)) (ti-menu-load-string "/solve/iterate 1") '
        '(format pressure-out "~a,~a~%" i (rpgetvar \'periodic/pressure-derivative)))',
        '(close-output-port pressure-out)',
    ]))
    # The case02 template ends by entering an interactive pressure-derivative prompt.
    if commands[-1].strip() == "/define/periodic-conditions/massflow-rate-specification":
        commands.pop()
    journal_text = "\n".join(commands).replace("case02_rib", "rib") + "\n"
    directory.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory.parent) as temp:
        staged = Path(temp)/"ready"
        staged.mkdir()
        checks = write_msh(staged/"rib.msh", P,e,w,xr,H)
        checks.update(pitch_mm=pitch, rib_height_mm=height, rib_width_mm=width,
                      rib_left_mm=left, bulk_x_mm=bulk, heat_flux_W_m2=flux,
                      expected_heat_W_m=10000*P)
        (staged/"solve.jou").write_text(journal_text)
        (staged/"mesh_checks.json").write_text(json.dumps(checks,indent=2))
        staged.rename(directory)
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    for name in ("pitch_mm","height_mm","width_mm","left_mm","bulk_x_mm"):
        parser.add_argument(name, type=float)
    parser.add_argument("--template",type=Path,default=Path(__file__).with_name("theo_case02_rib.jou"))
    args = parser.parse_args()
    prepare(args.directory,args.template,args.pitch_mm,args.height_mm,args.width_mm,args.left_mm,args.bulk_x_mm)
