import numpy as np
import awkward as ak
import vector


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

    llps = vector.zip({
        "pt": llp_data["llp_pt"],
        "eta": llp_data["llp_eta"],
        "phi": llp_data["llp_phi"],
    })
    jets = vector.zip({
        "pt": jet_data["jet_pt"],
        "eta": jet_data["jet_eta"],
        "phi": jet_data["jet_phi"],
    })

    pairs = ak.cartesian({"llp": llps, "jet": jets}, nested=True)
    dR = pairs["llp"].deltaR(pairs["jet"])
    smallest_dR = ak.fill_none(ak.min(dR, axis=-1), np.inf)

    return ak.to_numpy(ak.flatten(llp_data[smallest_dR < minDeltaR][x_axis]))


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


from dataclasses import dataclass

from func_adl_servicex_xaodr25 import FADLStream
from func_adl_servicex_xaodr25.xAOD.eventinfo_v1 import EventInfo_v1
from func_adl_servicex_xaodr25.xAOD.truthparticle_v1 import TruthParticle_v1
from func_adl_servicex_xaodr25.xAOD.trackparticle_v1 import TrackParticle_v1
from func_adl_servicex_xaodr25.xAOD.jet_v1 import Jet_v1
from func_adl_servicex_xaodr25.xAOD.vertex_v1 import Vertex_v1

from typing import Any, Tuple, TypeVar
from func_adl import func_adl_callable, ObjectStream
import ast

T = TypeVar("T")


@dataclass
class TopLevelEvent:
    event_info: EventInfo_v1
    llps: FADLStream[TruthParticle_v1]
    tracks: FADLStream[TrackParticle_v1]
    id_tracks: FADLStream[TrackParticle_v1]
    truth_pileup: FADLStream[TruthParticle_v1]
    l1_jets: FADLStream[Jet_v1]
    jets: FADLStream[Jet_v1]
    primary_vertices: FADLStream[Vertex_v1]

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
                "std::vector<TrigCompositeUtils::LinkInfo<xAOD::JetContainer>> features_vector = m_trigDec->features<xAOD::JetContainer>(trigger, TrigDefs::Physics, container);",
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


def _l1_tav_decision_processor(
    stream: ObjectStream[T], call: ast.Call
) -> Tuple[ObjectStream[T], ast.Call]:
    stream = stream.MetaData({
        "metadata_type": "inject_code",
        "name": "l1_tav_decision_library",
        "link_libraries": ["xAODTrigger"],
    })
    stream = stream.MetaData({
        "metadata_type": "add_cpp_function",
        "name": "l1_tav_decision",
        "include_files": ["xAODTrigger/TrigDecision.h"],
        "arguments": ["ctp_id", "expected_smk"],
        "code": [
            "const xAOD::TrigDecision* trigger_decision = nullptr;",
            'ANA_CHECK(evtStore()->retrieve(trigger_decision, "xTrigDecision"));',
            "const auto& words = trigger_decision->tav();",
            "const auto word_index = static_cast<std::size_t>(ctp_id / 32);",
            "const bool valid_bit = trigger_decision->smk() == expected_smk && ctp_id >= 0 && word_index < words.size();",
            "const int decision = valid_bit ? static_cast<int>((words[word_index] >> (ctp_id % 32)) & 1u) : -1;",
        ],
        "result_name": "decision",
        "return_type": "int",
    })
    return stream, call


@func_adl_callable(_l1_tav_decision_processor)
def l1_tav_decision(ctp_id: int, expected_smk: int) -> int:
    """Return the recorded L1 accept bit, or -1 for an unexpected menu or missing bit."""
    ...


def _add_truth_containers(s: ObjectStream[T]) -> ObjectStream[T]:
    return s.MetaData(
        {
            "metadata_type": "inject_code",
            "name": "truth_particle_link",
            "header_includes": [
                "xAODTruth/TruthParticle.h",
                "xAODTruth/TruthParticleContainer.h",
                "AthLinks/ElementLink.h",
            ],
            "private_members": [],
            "instance_initialization": [],
            "initialize_lines": [],
            "link_libraries": ["xAODTruth"],
        }
    )


def _track_truth_barcode_processor(
    s: ObjectStream[T], a: ast.Call
) -> Tuple[ObjectStream[T], ast.Call]:
    new_s = s.MetaData(
        {
            "metadata_type": "add_cpp_function",
            "name": "track_truth_barcode",
            "include_files": [
                "xAODTruth/TruthParticle.h",
                "xAODTruth/TruthParticleContainer.h",
            ],
            "arguments": ["offline_object"],
            "code": [
                "int barcode = -1;",
                "typedef ElementLink<xAOD::TruthParticleContainer> TruthLink_t;",
                'static SG::AuxElement::Accessor<TruthLink_t> truthAcc("truthParticleLink");',
                "static SG::AuxElement::Accessor<int> barcodeAcc(\"barcode\");",
                "if (truthAcc.isAvailable(*offline_object) && truthAcc(*offline_object).isValid()) {",
                "const xAOD::TruthParticle* tp = *truthAcc(*offline_object);",
                "if (tp && barcodeAcc.isAvailable(*tp)) { barcode = barcodeAcc(*tp); }",
                "}",
            ],
            "result_name": "barcode",
            "return_type": "int",
        }
    )
    return (_add_truth_containers(new_s), a)


@func_adl_callable(_track_truth_barcode_processor)
def track_truth_barcode(offline_object: TrackParticle_v1) -> int: ...


def select_fiducial(data):
    """Keep events with at least one truth LLP passing all four cuts."""
    fiducial = (
        (data.pt > 30) & (abs(data.eta) < 1.4)
        & (data.lxy > 2000) & (data.lxy < 3800)
    )
    return data[ak.any(fiducial, axis=1)]


def trigger_or(events):
    """Propagate missing decisions even when another trigger passes."""
    return (events.jJ160 == 1) | (events.eTAU40HT == 1) | (events.eTAU60HM == 1)


def pileup_groups(events, bins):
    """Yield populated bins in order, keeping event records in Awkward."""
    order = ak.argsort(bins)
    labels = bins[order]
    sizes = ak.run_lengths(labels)
    return ak.unflatten(events[order], sizes)


def run4_counts(by_sample, columns):
    """Summarize L1 and optional emulated HLT decisions by nearest five in mu."""
    import pandas as pd

    rows = []
    for (pileup, sample), events in by_sample.items():
        bins = 5 * np.rint(events.mu / 5)
        if not ak.all(np.isfinite(bins)):
            raise ValueError("Nonfinite pileup in Run 4 input")
        for group in pileup_groups(ak.with_field(events, bins, "mu_bin"), bins):
            row = {"Pileup": pileup, "Sample": sample, "mu_bin": group.mu_bin[0],
                   "Events": len(group)}
            for key in columns:
                row[key] = ak.sum(group[key])
                if "HLT" in group.fields:
                    row["HLT_" + key] = ak.sum(group.HLT & (group[key] == 1))
            rows.append(row)

    counts = pd.DataFrame(rows)
    pooled = counts.groupby(["Pileup", "mu_bin"], as_index=False).sum(numeric_only=True)
    pooled["Sample"] = "Inclusive"
    return pd.concat([counts, pooled], ignore_index=True)
