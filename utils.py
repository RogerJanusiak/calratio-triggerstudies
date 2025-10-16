import numpy as np
import awkward as ak
import matplotlib.pyplot as plt

def delta_phi(phi_a, phi_b):
    dphi = phi_a - phi_b
    return np.mod(dphi + np.pi, 2 * np.pi) - np.pi

def deltaR2( rapidity1, phi1, rapidity2, phi2 ):
    dPhi = delta_phi(phi1, phi2)
    dRapidity = rapidity1 - rapidity2
    return dRapidity * dRapidity + dPhi * dPhi

def deltaR( rapidity1, phi1, rapidity2, phi2 ):
    return np.sqrt(deltaR2(rapidity1, phi1, rapidity2, phi2))

def calculate_efficiency(numerator, denominator):
    efficiency = np.divide(numerator, denominator, out=np.zeros_like(numerator, dtype=float), where=denominator != 0)
    efficiency_error = np.sqrt(efficiency * (1 - efficiency) / denominator)
    return efficiency, efficiency_error

def get_matched_data(llp_data, jet_data, x_axis = "llp_pt", minDeltaR = 0.2):
    dR = deltaR(llp_data["llp_eta"], llp_data["llp_phi"], jet_data["HLT_jet_eta"][:, None], jet_data["HLT_jet_phi"][:, None])
    smallest_dR = ak.min(dR, axis=-1)

    return ak.to_numpy(ak.flatten(llp_data[smallest_dR < minDeltaR][x_axis]))

def get_smalled_dr(llp_data, jet_data):
    dR = deltaR(llp_data["llp_eta"], llp_data["llp_phi"], jet_data["jet_eta"][:, None], jet_data["jet_phi"][:, None])
    return ak.min(dR, axis=-1)

def print_data(data, num_events=0):
    if num_events > 0:
        data = data[:num_events]  # take the first num_events
    for i, event in enumerate(data):
        if event is None:
            continue  # skip masked-out or missing events
        print(f"\nEvent {i}:")
        for key in event.fields:
            print(f"  {key}: {event[key]}")

def make_placeholder(array, default_value=-1):
    fields = array[0].fields
    placeholder_record = {}

    for f in fields:
        val = array[0][f]
        if isinstance(val, (int, float, np.integer, np.floating)):
            placeholder_record[f] = default_value
        elif isinstance(val, str):
            placeholder_record[f] = ""
        elif isinstance(val, (list, ak.Array)):
            placeholder_record[f] = []
        else:
            placeholder_record[f] = None

    placeholder = ak.Array([placeholder_record])
    return placeholder

colors = {
    "l1": "#0072B2",
    "l1_secondary": "#003C66",
    "l1_tertiary": "#A5D0ED",      # slightly darker light blue

    "gev": "#E69F00",
    "gev_secondary": "#FFB733",
    "gev_tertiary": "#FFD68A",     # slightly darker pastel orange

    "calratio": "#D55E00",
    "calratio_secondary": "#A44700",
    "calratio_tertiary": "#EAB07E", # slightly darker warm orange

    "track": "#56B4E9",
    "track_secondary": "#9AD0F3",
    "track_tertiary": "#BDE3F7"    # slightly darker pale blue
}

