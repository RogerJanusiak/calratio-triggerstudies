"""Shared presentation for the CalRatio simulation studies."""

import matplotlib.pyplot as plt
import mplhep as hep


def use_atlas_style():
    """Use ATLAS defaults with text sized for multi-panel notebook figures."""
    hep.style.use("ATLAS")
    plt.rcParams.update({
        "font.size": 12,
        "axes.labelsize": 14,
        "axes.titlesize": 13,
        "xtick.labelsize": 12,
        "ytick.labelsize": 12,
        "legend.fontsize": 12,
        "mathtext.bfit": "TeX Gyre Heros:bold:italic",
    })


def atlas_header(fig, description, **kwargs):
    """Label the simulation once above all panels."""
    fig.suptitle(
        r"$\mathbfit{ATLAS}$ Simulation Internal" + "     " + description,
        x=0.025, ha="left", fontsize=15, **kwargs,
    )
