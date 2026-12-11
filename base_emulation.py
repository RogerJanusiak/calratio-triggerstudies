import awkward as ak
import numpy as np
import vector

from servicex import deliver, dataset
from servicex_analysis_utils import to_awk
from func_adl_servicex_xaodr25 import cpp_float, FuncADLQueryPHYS

import calratioemulation.queries as queries
from calratioemulation.utils import *

trigger = 'HLT_j0_L1jJ160'
sample_modifier = 'E_Base'


def get_data(background_files_n: int = None):
    results = deliver(
        queries.get_spec(
            query=queries.get_full_query(trigger),
            sample_modifier=sample_modifier,
            background_files_number=background_files_n,
        )
    )

    return to_awk(results)


def apply_emulation(
    data,
    jet_pt_cut=30,
    log_ratio_cut=1.2,
    track_pt_cut=2,
    min_delta_r=0.2,
):
    """Emulate the full CalRatio chain on top of the L1 jet trigger.

    ``trigger`` only applies the L1 seed, so every offline step is emulated
    here: the jet pt cut, the CalRatio log ratio cut, and the track veto. A jet
    fires the chain when it passes all three, and an event fires when any of
    its jets do.

    Parameters
    ----------
    data : dict
        Output of ``get_data()``.
    jet_pt_cut : float
        Minimum jet pt, in GeV.
    log_ratio_cut : float
        Minimum ``log10(1 / EMFrac - 1)``. Jets with a negative EMFrac give a
        NaN log ratio and are kept, matching the online behaviour; jets with
        an EMFrac at or above 1 are always rejected.
    track_pt_cut : float
        Minimum track pt, in GeV, for a track to veto a jet.
    min_delta_r : float
        A jet is vetoed when a surviving track is within this dR of it.

    Returns
    -------
    dict
        The signal and background samples, each with the per-jet log ratio,
        per-jet minimum dR to a surviving track, per-jet chain decision, and
        the per-event ``passed`` flag added.
    """
    signal_sample_name, background_sample_name = queries.get_sample_names(sample_modifier)

    emulated = {}
    for sample_name in (signal_sample_name, background_sample_name):
        sample = data[sample_name]

        jet_emf = sample["jet_emf"]
        with np.errstate(divide="ignore", invalid="ignore"):
            log_ratio = np.log10(1.0 / jet_emf - 1.0)

        gev_passed = sample["jet_pt"] >= jet_pt_cut
        calratio_passed = (jet_emf < 1) & (
            (log_ratio >= log_ratio_cut) | np.isnan(log_ratio)
        )

        track_data = sample[[
            "track_pt", "track_eta", "track_phi", "track_z0", "track_vz",
            "track_theta", "track_d0", "track_qOverP", "track_pv_z",
        ]]


        cut_track_data = track_data[track_data["track_pt"] >= track_pt_cut]

        tracks = vector.zip({
            "pt": cut_track_data["track_pt"],
            "eta": cut_track_data["track_eta"],
            "phi": cut_track_data["track_phi"],
        })
        jets = vector.zip({
            "pt": sample["jet_pt"],
            "eta": sample["jet_eta"],
            "phi": sample["jet_phi"],
        })

        pairs = ak.cartesian({"jet": jets, "track": tracks}, nested=True)
        dR = pairs["jet"].deltaR(pairs["track"])
        
        min_dR_per_jet = ak.min(dR, axis=-1)
        min_dR_per_jet = ak.fill_none(min_dR_per_jet, np.inf)

        track_passed = min_dR_per_jet >= min_delta_r

        sample["jet_passed"] = gev_passed & calratio_passed & track_passed
        sample["passed"] = ak.any(sample["jet_passed"], axis=1)

        emulated[sample_name] = sample

    return emulated
