from func_adl_servicex_xaodr25 import cpp_float, FuncADLQueryPHYS

import sys
import os

sys.path.append(os.path.abspath("../../"))

from utils import *


trigger = 'HLT_j30_momemfrac024_calratio_notrack_L1jJ160'
jet_container = 'HLT_AntiKt4EMTopoJets_subjesIS'


def get_sample_names(sample_modifier: str) -> tuple[str, str]:
    """Get the names of the signal and background samples.

    Parameters
    ----------
    sample_modifier : str
        A string to prepend to the sample names. This is useful for distinguishing
        between different studies.

    Returns
    -------
    tuple[str, str]
        The names of the signal and background samples.
    """
    signal_name = f"{sample_modifier}SignalSample"
    background_name = f"{sample_modifier}BackgroundSample"

    return signal_name, background_name


def get_spec(query, sample_modifier: str) -> dict:
    """Build the ServiceX spec for the LLP/jet/track query.

    Parameters
    ----------
    query : ObjectStream[dict]
        The query to run. This should be the output of ``get_full_query`` or
        ``get_event_pass_query``.
    """

    from servicex import dataset

    signal_name, background_name = get_sample_names(sample_modifier)

    return {
    "Sample": [
        {
            "Name": background_name,
            "Dataset": dataset.Rucio("user.rjanusia:user.rjanusia.calratio.test_build.HITStoAOD.20260724_125924_myAOD.pool.root"),
            "Query": query,
        },
        {
            "Name": signal_name,
            "Dataset": dataset.Rucio("user.rjanusia:CalRatio_Emulation_AOD_v3"),
            "Query": query,
        }
    ],
}


def get_full_query(trigger=trigger) -> ObjectStream[dict]:
    """Build the full LLP/jet/track query.

    This gets all of the information needed for the emulation and tests.

    Parameters
    ----------
    trigger : str
        Trigger used to select jets. A jet "passes" when it matches
        (dR < 0.01) an HLT jet that fired ``trigger``. Only passing jets are
        kept, and only events with at least one such jet.
    """

    query = FuncADLQueryPHYS()
    query_preselection = (query
        .Select(
            lambda e: TopLevelEvent(
                event_info = e.EventInfo("EventInfo"),
                llps = (
                    e.TruthParticles("TruthParticles")
                    .Where(lambda truth: truth.absPdgId() == 35)
                ),
                tracks = (
                    e.TrackParticles('HLT_IDTrack_FS_FTF', calibrate=False)
                ),
                jets = (
                    e.Jets(jet_container, calibrate=False)
                    .Where(lambda j: tdt_jet_passed(trigger, j, jet_container))
                ),
                primary_vertices = (
                    e.Vertices('PrimaryVertices')
                ),
            )
        )
        .Where(lambda e: e.jets.Count() > 0)
    )

    return query_preselection.Select(
        lambda e: {
            # Event-level variables
            'mu': e.event_info.averageInteractionsPerCrossing(),
            'weight': e.event_info.mcEventWeight(0),

            # LLPs
            'llp_pt': [l.pt() / 1000.0 for l in e.llps],
            'llp_eta': [l.eta() for l in e.llps],
            'llp_phi': [l.phi() for l in e.llps],
            'llp_Lxy': [l.decayVtx().perp() for l in e.llps],

            #Tracks
            'track_pt': [t.pt() / 1000.0 for t in e.tracks],
            'track_eta': [t.eta() for t in e.tracks],
            'track_phi': [t.phi() for t in e.tracks],
            'track_z0': [t.z0() for t in e.tracks],
            "track_vz": e.tracks.Select(lambda t: t.vz()),
            'track_theta': [t.theta() for t in e.tracks],
            'track_d0': [t.d0() for t in e.tracks],
            'track_qOverP': [t.qOverP() for t in e.tracks],

            'track_pv_z': [e.primary_vertices.Where(lambda v: v.vertexType() == 1).First().z() for t in e.tracks],

            # HLT Jets
            'jet_pt': [j.pt() / 1000.0 for j in e.jets],
            'jet_eta': [j.eta() for j in e.jets],
            'jet_phi': [j.phi() for j in e.jets],
            'jet_emf': [j.getAttribute[cpp_float]('EMFrac') for j in e.jets],

            trigger: 1,
        }
    )


def get_event_pass_query(trigger, jet_container='HLT_AntiKt4EMTopoJets_subjesIS') -> ObjectStream[dict]:
    """Build the event pass LLP/jet/track query.

    This query will return jet pt for only the jets that have passed the trigger that is being passed into the function. 
    This reduces the total file size from the full query by an order of magnitude, but is only useful for significance.

    Parameters
    ----------
    trigger : str
        Trigger whose per-jet decision is written to ``jet_passed``. A jet
        "passes" when it matches (dR < 0.01) an HLT jet that fired ``trigger``.
    """

    query = FuncADLQueryPHYS()
    query_preselection = (query
        .Select(
            lambda e: TopLevelEvent(
                event_info = e.EventInfo("EventInfo"),
                jets = (
                    e.Jets(jet_container, calibrate=False)
                    .Where(lambda j: tdt_jet_passed(trigger, j, jet_container))
                ),
            )
        )
    )

    return query_preselection.Select(
        lambda e: {
            'mu': e.event_info.averageInteractionsPerCrossing(),
            'weight': e.event_info.mcEventWeight(0),

            'jet_pt': [j.pt() / 1000 for j in e.jets],
            trigger: 1,
        }
    )