import awkward as ak
import numpy as np
import pandas as pd
import vector
import xgboost as xgb
import os

from servicex import deliver
from servicex_analysis_utils import to_awk

import calratioemulation.queries as queries
from calratioemulation.utils import *

trigger = 'HLT_j30_momemfrac024_calratio_notrack_L1jJ160'
sample_modifier = 'E_MLTrack'


def get_data(background_files_n: int = None):
    results = deliver(
        queries.get_spec(
            query=queries.get_full_query(trigger),
            sample_modifier=sample_modifier,
            background_files_number=background_files_n,
        )
    )

    return to_awk(results)


def apply_emulation(data, ml_score_cut=0.5, model_path=None):
    """Apply the track veto using an external XGBoost model."""
    if model_path is None:
        model_path = os.environ.get("CALRATIO_TRACK_MODEL")
    if not model_path:
        raise ValueError("Pass model_path or set CALRATIO_TRACK_MODEL to an XGBoost model file.")
    ml_model = xgb.Booster()
    ml_model.load_model(model_path)

    signal_sample_name, background_sample_name = queries.get_sample_names(sample_modifier)

    emulated = {}
    for sample_name in (signal_sample_name, background_sample_name):
        sample = data[sample_name]

        track_data = sample[[
            "track_pt", "track_eta", "track_phi", "track_z0", "track_vz",
            "track_theta", "track_d0", "track_qOverP", "track_pv_z",
        ]]

        track_data["track_delta_z0"] = (
            track_data["track_z0"] + track_data["track_vz"] - track_data["track_pv_z"]
        )

        flat_features = pd.DataFrame({
            "pt":       ak.to_numpy(ak.flatten(track_data["track_pt"])),
            "phi":      ak.to_numpy(ak.flatten(track_data["track_phi"])),
            "eta":      ak.to_numpy(ak.flatten(track_data["track_eta"])),
            "d0":       ak.to_numpy(ak.flatten(track_data["track_d0"])),
            "qOverP":   ak.to_numpy(ak.flatten(track_data["track_qOverP"])),
            "delta_z0": ak.to_numpy(ak.flatten(track_data["track_delta_z0"])),
            "theta":    ak.to_numpy(ak.flatten(track_data["track_theta"])),
        })

        ml_scores_flat = ml_model.predict(xgb.DMatrix(flat_features))
        track_data["ml_score"] = ak.unflatten(ml_scores_flat, ak.num(track_data["track_pt"]))

        cut_track_data = track_data[track_data["ml_score"] < ml_score_cut]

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

        sample["track_delta_z0"] = track_data["track_delta_z0"]
        sample["track_ml_score"] = track_data["ml_score"]
        sample["jet_min_dR"] = min_dR_per_jet
        sample["passed"] = ak.any(min_dR_per_jet >= 0.2, axis=1)

        emulated[sample_name] = sample

    return emulated
