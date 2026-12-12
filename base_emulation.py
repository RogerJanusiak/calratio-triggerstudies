import awkward as ak
import numpy as np
import vector

if __package__:
    from . import queries
else:
    import queries

trigger = 'HLT_j0_L1jJ160'
sample_modifier = 'E_Base'


def get_data(background_files_n: int = None):
    from servicex import deliver
    from servicex_analysis_utils import to_awk

    results = deliver(
        queries.get_spec(
            query=queries.get_full_query(trigger),
            sample_modifier=sample_modifier,
            background_files_number=background_files_n,
        )
    )

    return to_awk(results)


def calratio_jet_mask(
    sample, jet_pt_cut=30, log_ratio_cut=1.2, track_pt_cut=2, min_delta_r=0.2,
):
    """Apply the baseline jet pT, calorimeter ratio, and track-veto cuts."""
    jet_emf = sample["jet_emf"]
    with np.errstate(divide="ignore", invalid="ignore"):
        log_ratio = np.log10(1.0 / jet_emf - 1.0)
    calratio_passed = (jet_emf < 1) & (
        (log_ratio >= log_ratio_cut) | np.isnan(log_ratio)
    )

    track_mask = sample["track_pt"] >= track_pt_cut
    tracks = vector.zip({
        "pt": sample["track_pt"][track_mask],
        "eta": sample["track_eta"][track_mask],
        "phi": sample["track_phi"][track_mask],
    })
    jets = vector.zip({
        "pt": sample["jet_pt"],
        "eta": sample["jet_eta"],
        "phi": sample["jet_phi"],
    })
    pairs = ak.cartesian({"jet": jets, "track": tracks}, nested=True)
    min_dr = ak.fill_none(ak.min(pairs["jet"].deltaR(pairs["track"]), axis=-1), np.inf)
    return (sample["jet_pt"] >= jet_pt_cut) & calratio_passed & (min_dr >= min_delta_r)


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
        The signal and background samples with ``jet_passed`` and event-level
        ``passed`` flags added.
    """
    signal_sample_name, background_sample_name = queries.get_sample_names(sample_modifier)

    emulated = {}
    for sample_name in (signal_sample_name, background_sample_name):
        sample = data[sample_name]

        sample["jet_passed"] = calratio_jet_mask(
            sample, jet_pt_cut, log_ratio_cut, track_pt_cut, min_delta_r,
        )
        sample["passed"] = ak.any(sample["jet_passed"], axis=1)

        emulated[sample_name] = sample

    return emulated
