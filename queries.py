from func_adl_servicex_xaodr25 import cpp_float, FuncADLQueryPHYS

from func_adl import ObjectStream

if __package__:
    from .utils import TopLevelEvent, l1_tav_decision, tdt_jet_passed
else:
    from utils import TopLevelEvent, l1_tav_decision, tdt_jet_passed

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


def get_spec(query, sample_modifier: str, background_files_number: int = None) -> dict:
    """Build the ServiceX spec for the LLP/jet/track query.

    Parameters
    ----------
    query : ObjectStream[dict]
        The query to run. This should be the output of ``get_full_query`` or
        ``get_event_pass_query``.
    background_files_number : int
        The number of background files to include in the query.
    """

    from servicex import dataset

    signal_name, background_name = get_sample_names(sample_modifier)

    return {
    "Sample": [
        {
            "Name": background_name,
            "Dataset": dataset.Rucio("user.rjanusia:user.rjanusia.calratio.test_build.HITStoAOD.20260724_125924_myAOD.pool.root", num_files=background_files_number),
            "Query": query,
        },
        {
            "Name": signal_name,
            "Dataset": dataset.Rucio("user.rjanusia:CalRatio_Emulation_AOD_v3"),
            "Query": query,
        }
    ],
}


def get_full_query(trigger) -> ObjectStream[dict]:
    """Build the Run 3 LLP/jet/track query.

    This query will return all events that have at least 1 jet that passed the trigger specified. 
    This means that the total number of events returned cannot be used as a denominator for any calculations.
    You will need to use get_event_pass_query function to get this number. This is done in order to keep
    result sizes low for quick loading into awkward.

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

    The query returned by this function will return all of the events that have passed `HLT_j0_L1jJ160`. 
    It will only return the jets that have passed the trigger specified. 

    Parameters
    ----------
    trigger : str
        Trigger whose per-jet decision is written to ``jet_passed``. A jet
        "passes" when it matches (dR < 0.01) an HLT jet that fired ``trigger``.
    jet_container : str
        Name of the jet container to use for the query. This is used to select
        the jets that are checked for passing the trigger. The default is
        ``HLT_AntiKt4EMTopoJets_subjesIS``.
    """

    query = FuncADLQueryPHYS()
    query_preselection = (
        query
        .Select(
            lambda e: TopLevelEvent(
                event_info=e.EventInfo("EventInfo"),
                l1_jets=(
                    e.Jets(jet_container, calibrate=False)
                    .Where(lambda j: tdt_jet_passed('HLT_j0_L1jJ160', j, jet_container))
                ),
                jets=(
                    e.Jets(jet_container, calibrate=False)
                    .Where(lambda j: tdt_jet_passed(trigger, j, jet_container))
                ),
            )
        )
        .Where(lambda e: e.l1_jets.Count() > 0)
    )

    return query_preselection.Select(
        lambda e: {
            'mu': e.event_info.averageInteractionsPerCrossing(),
            'weight': e.event_info.mcEventWeight(0),

            'jet_pt': [j.pt() / 1000 for j in e.jets],
            trigger: 1,
        }
    )


def get_run4_query(seed_ctp_id: int, seed_menu_smk: int) -> ObjectStream[dict]:
    """Keep every Run 4 event for inclusive and post-L1 efficiency estimates."""
    jet_key = "HLT_AntiKt4EMTopoJets_nojcalib"
    track_key = "HLT_IDTrack_FS_FTF"

    return (
        FuncADLQueryPHYS()
        .Select(
            f'lambda event: {{"seed": l1_tav_decision({seed_ctp_id}, {seed_menu_smk}), '
            f'"jets": event.Jets({jet_key!r}, calibrate=False), '
            f'"tracks": event.TrackParticles({track_key!r}, calibrate=False), '
            '"mu": event.EventInfo("EventInfo").averageInteractionsPerCrossing()}'
        )
        .Select(
            lambda e: {
                "seed": e.seed,
                "mu": e.mu,
                "jet_pt": [jet.pt() / 1000.0 for jet in e.jets],
                "jet_eta": [jet.eta() for jet in e.jets],
                "jet_phi": [jet.phi() for jet in e.jets],
                "jet_emf": [jet.getAttribute[cpp_float]("EMFrac") for jet in e.jets],
                "track_pt": [track.pt() / 1000.0 for track in e.tracks],
                "track_eta": [track.eta() for track in e.tracks],
                "track_phi": [track.phi() for track in e.tracks],
            }
        )
    )
