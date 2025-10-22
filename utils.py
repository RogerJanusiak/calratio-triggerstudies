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

from func_adl import ObjectStream
from func_adl_servicex_xaodr25 import FuncADLQueryPHYS

import servicex_local as sx_local

from servicex import deliver, Sample, ServiceXSpec
from servicex_analysis_utils import to_awk

def build_sx_spec(query, ds_name: str, run_locally: bool = False):
    """Build a ServiceX spec from the given query and dataset."""

    dataset, use_local = sx_local.find_dataset(ds_name, prefer_local=run_locally)

    if run_locally is not use_local:
        raise ValueError(f"Unable to run dataset {ds_name} locally.")

    if use_local:
        codegen_name, adaptor = sx_local.install_sx_local("docker://sslhep/servicex_func_adl_xaod_transformer:25.2.41", sx_local.Platform.singularity)
        backend_name = "local"
    else:
        backend_name = "servicex"
        codegen_name = "atlasr25"
        adaptor = ""

    # Build the ServiceX spec
    spec = ServiceXSpec(
        Sample=[
            Sample(
                Name="MySample",
                Dataset=dataset,
                Query=query,
                Codegen=codegen_name,
            ),
        ],
    )

    return spec, backend_name, adaptor

def get_data(ds_name: str, query: ObjectStream, ignore_cache = False, run_locally = False,):
    """Run a query against a dataset, either locally or remotely."""

    spec, backend_name, adaptor = build_sx_spec(query, ds_name, run_locally)
    if run_locally:
        sx_result = sx_local.deliver(
            spec, adaptor=adaptor, ignore_local_cache=ignore_cache
        )
    else:
        sx_result = deliver(
            spec, servicex_name=backend_name, ignore_local_cache=ignore_cache
        )

    result_list = to_awk(sx_result)["MySample"]

    return result_list

def sort_data_by_event(array: ak.Array, prefix: str = "track") -> ak.Array:
    """
    Sort and group Awkward Array objects (tracks or jets) by event/run.

    Parameters
    ----------
    array : ak.Array
        Input Awkward Array containing event data.
    prefix : str, optional
        Field name prefix (e.g., "track" or "jet").
    
    Returns
    -------
    ak.Array
        Grouped and sorted Awkward Array by event/run.
    """

    en_field = f"{prefix}_en"
    rn_field = f"{prefix}_rn"
    pt_field = f"{prefix}_pt"
    eta_field = f"{prefix}_eta"
    phi_field = f"{prefix}_phi"

    en = ak.to_numpy(array[en_field])
    rn = ak.to_numpy(array[rn_field])

    order = np.lexsort((en, rn))
    sorted_array = array[order]

    keys = np.stack((ak.to_numpy(sorted_array[rn_field]),
                     ak.to_numpy(sorted_array[en_field])), axis=1)
    _, _, counts = np.unique(keys, axis=0, return_index=True, return_counts=True)

    grouped = ak.unflatten(sorted_array, counts)

    collapsed = ak.zip({
        pt_field: grouped[pt_field],
        eta_field: grouped[eta_field],
        phi_field: grouped[phi_field],
        en_field: grouped[en_field],
        rn_field: grouped[rn_field],
    })

    unzipped = ak.unzip(collapsed)

    return ak.Array([
        {
            pt_field: pt,
            eta_field: eta,
            phi_field: phi,
            en_field: en,
            rn_field: rn,
        }
        for pt, eta, phi, en, rn in zip(
            unzipped[0], unzipped[1], unzipped[2], unzipped[3], unzipped[4]
        )
    ])

def filter_and_sort_by_event(llp_raw_data, actual_events):
    event_keys = np.stack([
        ak.to_numpy(llp_raw_data.runNumber),
        ak.to_numpy(llp_raw_data.eventNumber)
    ], axis=1)
    ref_keys = np.stack([
        ak.to_numpy(actual_events.runNumber),
        ak.to_numpy(actual_events.eventNumber)
    ], axis=1)

    ref_tuples = set(map(tuple, ref_keys))
    event_tuples = [tuple(k) for k in event_keys]
    mask = np.array([k in ref_tuples for k in event_tuples])

    filtered = llp_raw_data[mask]

    order = np.lexsort((
        ak.to_numpy(filtered.eventNumber),
        ak.to_numpy(filtered.runNumber)
    ))
    return filtered[order]

