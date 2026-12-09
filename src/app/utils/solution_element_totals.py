"""Total dissolved concentration of each element, from Solution.csv.

Solution.csv holds the molality (mol/kg water) of every aqueous species.
Spectroscopy (ICP-OES/MS) measures element totals, not species, so the
totals are what compares with experiment:

    total_e = sum_j a_ej * m_j

over the aqueous species j, with a_ej the formula matrix from the <A> block
of the operation's own GEMS DCH file. Reading the matrix, not parsing
species names, gets names like Fe2(OH)2+4 and Ca(SO4)@ right, and always
matches the thermodynamic data the run used.

H and O are left out (water dominates them; pH is offered separately), as is
the charge component Zz. Elements that are zero for the whole run are hidden.
"""

import logging
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

logger = logging.getLogger(__name__)

# Independent components that are not reported as element totals.
EXCLUDED_ICS = {"H", "O", "Zz"}

TOTAL_PREFIX = "Total "

# GEMS IC names that are not element symbols.
IC_LABELS = {"Nit": "N"}


def _block_lines(lines: List[str], tag: str) -> List[str]:
    """Lines after `<tag>` up to the next tag or comment line."""
    out: List[str] = []
    inside = False
    for line in lines:
        stripped = line.strip()
        if not inside:
            if stripped.startswith(f"<{tag}>"):
                inside = True
                rest = stripped[len(tag) + 2:].strip()
                if rest:
                    out.append(rest)
            continue
        if stripped.startswith("<") or stripped.startswith("#"):
            break
        out.append(stripped)
    return out


def read_formula_matrix(dch_path: Path) -> Tuple[List[str], Dict[str, List[float]]]:
    """Read IC names and the per-DC formula rows from a GEMS DCH file.

    Returns:
        (ic_names, {dc_name: [a_e for each IC]})
    """
    lines = dch_path.read_text(errors="replace").splitlines()
    ic_names = re.findall(r"'([^']*)'", " ".join(_block_lines(lines, "ICNL")))
    dc_names = re.findall(r"'([^']*)'", " ".join(_block_lines(lines, "DCNL")))
    values = [float(v) for v in " ".join(_block_lines(lines, "A")).split()]

    n_ic, n_dc = len(ic_names), len(dc_names)
    if n_ic == 0 or n_dc == 0 or len(values) != n_ic * n_dc:
        raise ValueError(
            f"{dch_path.name}: formula matrix has {len(values)} entries, "
            f"expected {n_dc} DCs x {n_ic} ICs")

    rows = {name: values[k * n_ic:(k + 1) * n_ic]
            for k, name in enumerate(dc_names)}
    return ic_names, rows


def find_dch_file(operation_dir: Path) -> Optional[Path]:
    """The GEMS DCH file in an operation folder, if any."""
    preferred = operation_dir / "thames-dch.dat"
    if preferred.exists():
        return preferred
    matches = sorted(operation_dir.glob("*dch.dat"))
    return matches[0] if matches else None


def add_element_totals(df: pd.DataFrame, dch_path: Path,
                       time_col: Optional[str] = None) -> pd.DataFrame:
    """Return a copy of a Solution.csv frame with "Total X" columns added.

    The totals (mol/kg water) come right after the time column, ahead of the
    roughly 80 species columns. Columns that are not DCs in the DCH are
    ignored.
    """
    ic_names, rows = read_formula_matrix(dch_path)
    species = [c for c in df.columns if c != time_col and c in rows]

    totals = {}
    for i, ic in enumerate(ic_names):
        if ic in EXCLUDED_ICS:
            continue
        coeffs = {s: rows[s][i] for s in species if rows[s][i] != 0.0}
        if not coeffs:
            continue
        total = sum(df[s].astype(float) * a for s, a in coeffs.items())
        if (total.abs() > 0.0).any():
            totals[f"{TOTAL_PREFIX}{IC_LABELS.get(ic, ic)}"] = total

    if not totals:
        return df

    out = df.copy()
    insert_at = 1 if time_col is not None and time_col in df.columns else 0
    for k, (name, series) in enumerate(totals.items()):
        out.insert(insert_at + k, name, series)
    return out
