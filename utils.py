from dataclasses import dataclass

import numpy as np
import awkward as ak
import hashlib

from func_adl_servicex_xaodr25 import FADLStream
from func_adl_servicex_xaodr25.xAOD.eventinfo_v1 import EventInfo_v1
from func_adl_servicex_xaodr25.xAOD.truthparticle_v1 import TruthParticle_v1
from func_adl_servicex_xaodr25.xAOD.trackparticle_v1 import TrackParticle_v1
from func_adl_servicex_xaodr25.xAOD.jet_v1 import Jet_v1

from typing import Tuple, TypeVar
from func_adl import func_adl_callable, ObjectStream
import ast


def delta_phi(phi_a, phi_b):
    dphi = phi_a - phi_b
    return np.mod(dphi + np.pi, 2 * np.pi) - np.pi


def deltaR2(rapidity1, phi1, rapidity2, phi2):
    dPhi = delta_phi(phi1, phi2)
    dRapidity = rapidity1 - rapidity2
    return dRapidity * dRapidity + dPhi * dPhi


def deltaR(rapidity1, phi1, rapidity2, phi2):
    return np.sqrt(deltaR2(rapidity1, phi1, rapidity2, phi2))


def calculate_efficiency(numerator, denominator):
    efficiency = np.divide(
        numerator,
        denominator,
        out=np.zeros_like(numerator, dtype=float),
        where=denominator != 0,
    )
    efficiency_error = np.sqrt(efficiency * (1 - efficiency) / denominator)
    return efficiency, efficiency_error


def get_matched_data(llp_data, jet_data, x_axis="llp_pt", minDeltaR=0.2, first_jet_only=False):
    if first_jet_only:
        jet_data = jet_data[:, 0:1]

    dR = deltaR(
        llp_data["llp_eta"],
        llp_data["llp_phi"],
        jet_data["jet_eta"][:, None],
        jet_data["jet_phi"][:, None],
    )
    smallest_dR = ak.min(dR, axis=-1)

    return ak.to_numpy(ak.flatten(llp_data[smallest_dR < minDeltaR][x_axis]))


# TODO: Add a better way to deal with two functions
def get_matched_data_noprefix(llp_data, jet_data, x_axis="llp_pt", minDeltaR=0.2):
    dR = deltaR(
        llp_data["llp_eta"],
        llp_data["llp_phi"],
        jet_data["jet_eta"][:, None],
        jet_data["jet_phi"][:, None],
    )
    smallest_dR = ak.min(dR, axis=-1)

    return ak.to_numpy(ak.flatten(llp_data[smallest_dR < minDeltaR][x_axis]))


def get_smalled_dr(llp_data, jet_data):
    dR = deltaR(
        llp_data["llp_eta"],
        llp_data["llp_phi"],
        jet_data["HLT_jet_eta"][:, None],
        jet_data["HLT_jet_phi"][:, None],
    )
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
    "l1_tertiary": "#A5D0ED",  # slightly darker light blue
    "gev": "#E69F00",
    "gev_secondary": "#FFB733",
    "gev_tertiary": "#FFD68A",  # slightly darker pastel orange
    "calratio": "#D55E00",
    "calratio_secondary": "#A44700",
    "calratio_tertiary": "#EAB07E",  # slightly darker warm orange
    "track": "#56B4E9",
    "track_secondary": "#9AD0F3",
    "track_tertiary": "#BDE3F7",  # slightly darker pale blue
}


def sort_data_by_event(array: ak.Array, prefix: str = "track") -> ak.Array:
    en_field = f"{prefix}_en"
    rn_field = f"{prefix}_rn"

    if en_field not in array.fields or rn_field not in array.fields:
        raise ValueError(f"Array must contain fields '{en_field}' and '{rn_field}'")

    en = ak.to_numpy(array[en_field])
    rn = ak.to_numpy(array[rn_field])

    order = np.lexsort((en, rn))
    sorted_array = array[order]

    keys = np.stack(
        (ak.to_numpy(sorted_array[rn_field]), ak.to_numpy(sorted_array[en_field])),
        axis=1,
    )
    _, _, counts = np.unique(keys, axis=0, return_index=True, return_counts=True)

    grouped = ak.unflatten(sorted_array, counts)

    collapsed_dict = {
        field: grouped[field] for field in grouped.fields if field.startswith(prefix)
    }

    collapsed = ak.zip(collapsed_dict)
    unzipped = ak.unzip(collapsed)

    field_names = list(collapsed_dict.keys())

    result = []
    for values in zip(*unzipped):
        entry = {field: val for field, val in zip(field_names, values)}
        result.append(entry)

    return ak.Array(result)


def filter_and_sort_by_event(llp_raw_data, actual_events):
    event_keys = np.stack(
        [ak.to_numpy(llp_raw_data.runNumber), ak.to_numpy(llp_raw_data.eventNumber)],
        axis=1,
    )
    ref_keys = np.stack(
        [ak.to_numpy(actual_events.runNumber), ak.to_numpy(actual_events.eventNumber)],
        axis=1,
    )

    ref_tuples = set(map(tuple, ref_keys))
    event_tuples = [tuple(k) for k in event_keys]
    mask = np.array([k in ref_tuples for k in event_tuples])

    filtered = llp_raw_data[mask]

    order = np.lexsort(
        (ak.to_numpy(filtered.eventNumber), ak.to_numpy(filtered.runNumber))
    )
    return filtered[order]


def sort_data_by_event_and_jet(array: ak.Array, prefix: str = "track") -> ak.Array:
    en_field = f"{prefix}_en"
    rn_field = f"{prefix}_rn"
    jet_field = f"{prefix}_jet_index"

    if (
        en_field not in array.fields
        or rn_field not in array.fields
        or jet_field not in array.fields
    ):
        raise ValueError(
            f"Array must contain fields '{en_field}', '{rn_field}', '{jet_field}'"
        )

    en = ak.to_numpy(array[en_field])
    rn = ak.to_numpy(array[rn_field])
    jet = ak.to_numpy(array[jet_field])

    order = np.lexsort((jet, en, rn))
    sorted_array = array[order]

    keys = np.stack((rn[order], en[order], jet[order]), axis=1)
    _, _, counts = np.unique(keys, axis=0, return_index=True, return_counts=True)

    grouped = ak.unflatten(sorted_array, counts)

    collapsed_dict = {
        field: grouped[field] for field in grouped.fields if field.startswith(prefix)
    }

    collapsed = ak.zip(collapsed_dict)
    unzipped = ak.unzip(collapsed)

    field_names = list(collapsed_dict.keys())

    result = []
    for values in zip(*unzipped):
        entry = {field: val for field, val in zip(field_names, values)}
        result.append(entry)

    return ak.Array(result)


def hash_fields(run, event, index):
    """
    Computes a unique numeric hash per jet while preserving jagged array structure.

    Parameters
    ----------
    run, event, index : awkward.Array
        Jagged arrays of jet information per event.

    Returns
    -------
    awkward.Array
        Jagged array of hashed jet IDs, same structure as input.
    """
    # Flatten all arrays to 1D
    flat_run = ak.flatten(run)
    flat_event = ak.flatten(event)
    flat_index = ak.flatten(index)

    # Create string keys for each jet
    keys = [f"{r}_{e}_{i}" for r, e, i in zip(flat_run, flat_event, flat_index)]

    # Compute 12-digit numeric hash
    flat_hashes = [
        int(hashlib.sha1(k.encode()).hexdigest(), 16) % (10**12) for k in keys
    ]

    # Re-nest hashes to original jagged structure
    return ak.unflatten(flat_hashes, ak.num(index))


def get_mask_data(mask):
    flat_mask = ak.flatten(mask, axis=None)

    n_true = ak.sum(flat_mask)
    n_total = len(flat_mask)
    n_false = n_total - n_true

    print("Total:", n_total)
    print("True :", n_true)
    print("False:", n_false)


T = TypeVar("T")


@dataclass
class TopLevelEvent:
    event_info: EventInfo_v1
    llps: FADLStream[TruthParticle_v1]
    tracks: FADLStream[TrackParticle_v1]
    jets: FADLStream[Jet_v1]


# TODO: Make this two functions, decision tool and other tools.
def _add_decision_tool(s: ObjectStream[T]) -> ObjectStream[T]:
    "Add code block for a decision tool initialization"
    return s.MetaData(
        {
            "metadata_type": "inject_code",
            "name": "trigger_decision_tool_hlt",
            "header_includes": [
                "TrigConfInterfaces/ITrigConfigTool.h",
                "TrigDecisionTool/TrigDecisionTool.h",
                "AsgTools/AnaToolHandle.h",
                "xAODBase/IParticleContainer.h",
                "xAODJet/Jet.h",
                "xAODJet/JetContainer.h",
            ],
            "private_members": [
                "asg::AnaToolHandle<TrigConf::ITrigConfigTool> m_trigConf;",
                "asg::AnaToolHandle<Trig::TrigDecisionTool> m_trigDec;",
            ],
            "instance_initialization": [
                'm_trigConf("TrigConf::xAODConfigTool/xAODConfigTool")',
                'm_trigDec("Trig::TrigDecisionTool/TrigDecisionTool")',
            ],
            "initialize_lines": [
                "ANA_CHECK (m_trigConf.initialize());",
                'ANA_CHECK (m_trigDec.setProperty("ConfigTool", m_trigConf.getHandle()));',
                'ANA_CHECK (m_trigDec.setProperty("TrigDecisionKey", "xTrigDecision"));',
                'ANA_CHECK(m_trigDec.setProperty("NavigationFormat", std::string("TrigComposite")));',
                'ANA_CHECK(m_trigDec.setProperty("HLTSummary", std::string("HLTNav_Summary_AODSlimmed")));',
                "ANA_CHECK (m_trigDec.initialize());",
            ],
            "link_libraries": ["TrigDecisionToolLib", "TrigConfInterfaces", "xAODJet"],
        }
    )


def _tdt_jet_passed_processor(
    s: ObjectStream[T], a: ast.Call
) -> Tuple[ObjectStream[T], ast.Call]:
    new_s = s.MetaData(
        {
            "metadata_type": "add_cpp_function",
            "name": "tdt_jet_passed",
            "include_files": ["TrigCompositeUtils/TrigCompositeUtils.h"],
            "arguments": ["trigger", "offline_object", "container"],
            "code": [
                "bool passed = false;",
                "if (m_trigDec->isPassed(trigger)) {",
                    'std::vector<TrigCompositeUtils::LinkInfo<xAOD::JetContainer>> features_vector = m_trigDec->features<xAOD::JetContainer>(trigger, TrigDefs::Physics, container);',
                    "double offline_eta = offline_object->eta();",
                    "double offline_phi = offline_object->phi();",
                    "for (const auto& linkInfo : features_vector) {",
                        "if (!linkInfo.link.isValid()) continue;",
                        "if (linkInfo.source == nullptr) continue;",
                        'if (linkInfo.source->name() != "H") continue;',
                        "const xAOD::Jet* jet = *(linkInfo.link);",
                        "double deta = jet->eta() - offline_eta;",
                        "double dphi = jet->phi() - offline_phi;",
                        "while (dphi > M_PI) dphi -= 2*M_PI;",
                        "while (dphi < -M_PI) dphi += 2*M_PI;",
                        "double dR = std::sqrt(deta*deta + dphi*dphi);",
                        "if (dR < 0.01) { passed = true; break; }",
                    "}",
                "}",
            ],
            "result_name": "passed",
            "return_type": "bool",
        }
    )
    return (_add_decision_tool(new_s), a)


@func_adl_callable(_tdt_jet_passed_processor)
def tdt_jet_passed(trigger: str, offline_object: Jet_v1, container: str) -> bool: ...



def _tdt_chain_fired_processor(
    s: ObjectStream[T], a: ast.Call
) -> Tuple[ObjectStream[T], ast.Call]:
    """Configure the backend to run the Trigger Decision Tool!

    Args:
        s (ObjectStream[T]): The stream func_adl is working on - and we can add meta data to.Tuple
        a (ast.Call): The callsite in case we need to modify it

    Returns:
        Tuple[ObjectStream[T], ast.Call]: Update stream and call site.
    """
    # Make sure the TDT is declared and send the code
    # for this particular function
    new_s = s.MetaData(
        {
            "metadata_type": "add_cpp_function",
            "name": "tdt_chain_fired",
            "include_files": [],
            "arguments": ["triggers"],
            "code": ["auto result = m_trigDec->isPassed(triggers,TrigDefs::Physics);"],
            "result_name": "result",
            "return_type": "bool",
        }
    )

    return _add_decision_tool(new_s), a


@func_adl_callable(_tdt_chain_fired_processor)
def tdt_chain_fired(triggers: str) -> bool:
    """Returns true if the event has any of the trigger chain names that have
    fired. Uses the ATLAS Trigger Decision Tool to query the event.

    Args:
        triggers (str): String specifying the triggers to check for. This is passed directly to the
        ATLAS TriggerDecisionTool, so can include any valid wildcards.

    Returns:
        bool: True if the TDT says this chain has fired on this event, false other wise.
    """
    ...

def _tdt_jet_source_name_processor(
    s: ObjectStream[T], a: ast.Call
) -> Tuple[ObjectStream[T], ast.Call]:
    new_s = s.MetaData(
        {
            "metadata_type": "add_cpp_function",
            "name": "tdt_jet_source_name",
            "include_files": ["TrigCompositeUtils/TrigCompositeUtils.h"],
            "arguments": ["trigger", "offline_object", "container"],
            "code": [
                'std::string source_name = "none";',
                "if (m_trigDec->isPassed(trigger)) {",
                    'std::vector<TrigCompositeUtils::LinkInfo<xAOD::JetContainer>> features_vector = m_trigDec->features<xAOD::JetContainer>(trigger, TrigDefs::Physics, container);',
                    "double offline_eta = offline_object->eta();",
                    "double offline_phi = offline_object->phi();",
                    "for (const auto& linkInfo : features_vector) {",
                        "if (!linkInfo.link.isValid()) continue;",
                        "const xAOD::Jet* jet = *(linkInfo.link);",
                        "double deta = jet->eta() - offline_eta;",
                        "double dphi = jet->phi() - offline_phi;",
                        "while (dphi > M_PI) dphi -= 2*M_PI;",
                        "while (dphi < -M_PI) dphi += 2*M_PI;",
                        "double dR = std::sqrt(deta*deta + dphi*dphi);",
                        "if (dR < 0.01) {",
                            "source_name = (linkInfo.source != nullptr) ? linkInfo.source->name() : \"null\";",
                            "break;",
                        "}",
                    "}",
                "}",
            ],
            "result_name": "source_name",
            "return_type": "std::string",
        }
    )
    return (_add_decision_tool(new_s), a)


@func_adl_callable(_tdt_jet_source_name_processor)
def tdt_jet_source_name(trigger: str, offline_object: Jet_v1, container: str) -> str: ...

def _tdt_jet_parent_name_processor(
    s: ObjectStream[T], a: ast.Call
) -> Tuple[ObjectStream[T], ast.Call]:
    new_s = s.MetaData(
        {
            "metadata_type": "add_cpp_function",
            "name": "tdt_jet_parent_name",
            "include_files": [
                "TrigCompositeUtils/TrigCompositeUtils.h",
                "xAODTrigger/TrigCompositeContainer.h",
            ],
            "arguments": ["trigger", "offline_object", "container"],
            "code": [
                'std::string parent_name = "none";',
                "if (m_trigDec->isPassed(trigger)) {",
                    'std::vector<TrigCompositeUtils::LinkInfo<xAOD::JetContainer>> features_vector = m_trigDec->features<xAOD::JetContainer>(trigger, TrigDefs::Physics, container);',
                    "double offline_eta = offline_object->eta();",
                    "double offline_phi = offline_object->phi();",
                    "for (const auto& linkInfo : features_vector) {",
                        "if (!linkInfo.link.isValid()) continue;",
                        "const xAOD::Jet* jet = *(linkInfo.link);",
                        "double deta = jet->eta() - offline_eta;",
                        "double dphi = jet->phi() - offline_phi;",
                        "while (dphi > M_PI) dphi -= 2*M_PI;",
                        "while (dphi < -M_PI) dphi += 2*M_PI;",
                        "double dR = std::sqrt(deta*deta + dphi*dphi);",
                        "if (dR < 0.01) {",
                            "if (linkInfo.source != nullptr && linkInfo.source->hasObjectLink(TrigCompositeUtils::seedString())) {",
                                "auto seedLink = linkInfo.source->objectLink<xAOD::TrigCompositeContainer>(TrigCompositeUtils::seedString());",
                                "if (seedLink.isValid()) parent_name = (*seedLink)->name();",
                            "}",
                            "break;",
                        "}",
                    "}",
                "}",
            ],
            "result_name": "parent_name",
            "return_type": "std::string",
        }
    )
    return (_add_decision_tool(new_s), a)


@func_adl_callable(_tdt_jet_parent_name_processor)
def tdt_jet_parent_name(trigger: str, offline_object: Jet_v1, container: str) -> str: ...
