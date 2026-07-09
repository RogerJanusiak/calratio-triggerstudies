import logging
import uproot
import numpy as np
import awkward as ak

from typing import Optional
from dataclasses import dataclass

from servicex import ServiceXSpec, Sample, deliver
from servicex import dataset as sx_dataset
from func_adl_servicex_xaodr25 import FuncADLQueryPHYS

from func_adl_servicex_xaodr25 import FADLStream
from func_adl_servicex_xaodr25.xAOD.eventinfo_v1 import EventInfo_v1
from func_adl_servicex_xaodr25.xAOD.trackparticle_v1 import TrackParticle_v1
from func_adl_servicex_xaodr25.xAOD.vertex_v1 import Vertex_v1

import ast
from func_adl import ObjectStream, func_adl_callable
from typing import Tuple, TypeVar

T = TypeVar("T")


sample_name = "TriggerTrackTrainingDataSample"


@dataclass
class RunConfig:
    ignore_cache: bool = False
    output: str = "training.parquet"
    count: Optional[int] = None
    num_files: Optional[int] = None


@dataclass
class TopLevelEvent:
    event_info: EventInfo_v1
    tracks: FADLStream[TrackParticle_v1]
    primary_vertices: FADLStream[Vertex_v1]


def download_raw_data(dataset: str, run_config: RunConfig):
    """
    Uses a ServiceX Query to download the raw data used for training.
    This function contains all ServiceX specific code.

    Args:
        dataset (str): The name of the dataset to fetch.
        run_config (RunConfig): Run configuration, including optional num_files limit.

    Returns:
        The raw data downloaded from ServiceX formatted as a list of the files.

    """

    def _add_label_tool(s: ObjectStream[T]) -> ObjectStream[T]:
        "Add code block for a label tool initialization"
        return s.MetaData(
            {
                "metadata_type": "inject_code",
                "name": "trigger_label_tool_hlt",
                "header_includes": [
                    "InDetTrackSystematicsTools/IInDetTrackTruthFilterTool.h",
                    "InDetTrackSystematicsTools/IInDetTrackTruthOriginTool.h",
                    "AsgTools/AnaToolHandle.h",
                    "AthContainers/ConstAccessor.h",
                ],
                "private_members": [
                    "asg::AnaToolHandle<InDet::IInDetTrackTruthOriginTool> m_trackOriginTool;",
                ],
                "instance_initialization": [
                    'm_trackOriginTool("InDet::InDetTrackTruthOriginTool/InDetTrackTruthOriginTool")',
                ],
                "initialize_lines": [
                    "ANA_CHECK (m_trackOriginTool.initialize());",
                ],
                "link_libraries": [
                    "InDetTrackSystematicsToolsLib",
                    "PATInterfaces",
                    "xAODTracking",
                    "AthContainers",
                ],
            }
        )


    def _get_track_origin_callable(
        s: ObjectStream[T], a: ast.Call
    ) -> Tuple[ObjectStream[T], ast.Call]:
        new_s = s.MetaData(
            {
                "metadata_type": "add_cpp_function",
                "name": "get_track_origin",
                "code": [
                    "int origin = -100;\n",
                    "if (m_trackOriginTool->getTruth(track) != nullptr) {\n",
                    "  origin = m_trackOriginTool->getTrackOrigin(track);\n",
                    "} else {\n",
                    "  const static SG::ConstAccessor<int> acc_ftagTruthOrigin(\"ftagTruthOriginLabel\");\n",
                    "  if (acc_ftagTruthOrigin.isAvailable(*track)) {\n",
                    "    int exclusive_origin = acc_ftagTruthOrigin(*track);\n",
                    "    switch (exclusive_origin) {\n",
                    "      case 0: origin = (0x1 << 1); break;   // Pileup\n",
                    "      case 1: origin = (0x1 << 0); break;   // Fake\n",
                    "      case 2: origin = 0; break;            // Primary\n",
                    "      case 3: origin = (0x1 << 11); break;  // FromB\n",
                    "      case 4: origin = (0x1 << 11) | (0x1 << 12); break; // FromBC\n",
                    "      case 5: origin = (0x1 << 12); break;  // FromC\n",
                    "      case 6: origin = (0x1 << 6); break;   // FromTau\n",
                    "      case 7: origin = (0x1 << 3) | (0x1 << 5) | (0x1 << 7) | (0x1 << 8) | (0x1 << 9) | (0x1 << 10); break; // OtherSecondary\n",
                    "      default: origin = -400 - exclusive_origin; break; // unexpected exclusive_origin value; recoverable\n",
                    "    }\n",
                    "  } else {\n",
                    "    origin = -500;  // getTruth is null AND ftagTruthOriginLabel decoration unavailable\n",
                    "  }\n",
                    "}\n",
                ],
                "include_files": [],
                "arguments": ["track"],
                "result_name": "origin",
                "return_type": "int",
            }
        )
        return _add_label_tool(new_s), a


    @func_adl_callable(_get_track_origin_callable)
    def get_track_origin(trk: TrackParticle_v1) -> int: ...

    query = FuncADLQueryPHYS()
    query_preselection = (query
        .Select(
            lambda e: TopLevelEvent(
                event_info = e.EventInfo("EventInfo"),
                tracks = (
                    e.TrackParticles('InDetTrackParticles', calibrate=False)
                ),
                primary_vertices = (
                    e.Vertices('PrimaryVertices')
                ),
            )
        )
    )

    track_training_query = query_preselection.Select(
        lambda e: {
            'mcEventWeight': [e.event_info.mcEventWeight(0) for t in e.tracks],
            
            'pv_z': [e.primary_vertices.Where(lambda v: v.vertexType() == 1).First().z() for t in e.tracks],

            'pt': [t.pt() / 1000.0 for t in e.tracks],
            'eta': [t.eta() for t in e.tracks],
            'phi': [t.phi() for t in e.tracks],
            'd0': [t.d0() for t in e.tracks],
            'z0': [t.z0() for t in e.tracks],
            'theta': [t.theta() for t in e.tracks],
            'qOverP': [t.qOverP() for t in e.tracks],
            'track_vz': [t.vz() for t in e.tracks],
            "origin": [get_track_origin(t) for t in e.tracks],
        }
    )

    rucio_dataset = sx_dataset.Rucio(dataset, num_files=run_config.num_files)

    spec = ServiceXSpec(
        Sample=[
            Sample(
                Name=sample_name,
                Dataset=rucio_dataset,
                Query=track_training_query
            ),
        ]
    )

    return deliver(spec)


def fetch_raw_data(dataset: str, run_config: RunConfig):
    downloaded_data = download_raw_data(dataset, run_config)

    if downloaded_data is None:
        raise ValueError("No results downloaded from ServiceX!")

    entries = 0
    for file in downloaded_data[sample_name]:
        f_data = uproot.open(file)["atlas_xaod_tree"].arrays()  # type: ignore
        entries += len(f_data)
        yield f_data  # type: ignore

    logging.info(f"Received {entries} entries.")


def fetch_training_data(dataset: str, run_config: RunConfig):
    raw_data = fetch_raw_data(dataset, run_config)
    for chunk in raw_data:
        yield chunk


def transform_to_training(chunk):
    chunk["delta_z0"] = chunk["z0"] + chunk["track_vz"] - chunk["pv_z"]
    chunk["pv_distance"] = np.abs(chunk["delta_z0"] * np.sin(chunk["theta"]))

    track_fields = [f for f in chunk.fields if f not in ("pv_z", "track_vz")]
    flat = {field: ak.flatten(chunk[field]) for field in track_fields}
    flat["pileup"] = ak.where((flat['origin'] & 2) != 0, 1, 0)
    return ak.Array(flat)


def run_fetch(dataset: str, run_config: RunConfig):
    result_list = fetch_training_data(dataset, run_config)

    data_queue = []
    file_index = 0
    event_size = 0
    track_count = 0
    for r in result_list:
        if len(r) == 0:
            continue
        r = transform_to_training(r)
        if run_config.count is not None:
            remaining = run_config.count - track_count
            if remaining <= 0:
                break
            if len(r) > remaining:
                r = r[:remaining]
        data_queue.append(r)
        event_size += r.nbytes
        track_count += len(r)
        if run_config.count is not None and track_count >= run_config.count:
            break
        if (event_size / 1_073_741_824) >= 4:  # 4 GB in-memory
            ak.to_parquet(
                ak.concatenate(data_queue, axis=0),
                run_config.output.replace(".parquet", f"_{file_index:03d}.parquet"),
                compression="ZSTD",
                compression_level=-7,
            )
            logging.info(
                f"Writing file {file_index:03d} with in-memory size "
                f"{event_size/1_073_741_824:0.2f} GB and "
                f"{sum(len(e) for e in data_queue):,} tracks."
            )
            data_queue = []
            file_index += 1
            event_size = 0

    if len(data_queue) > 0:
        full_file_data = ak.concatenate(data_queue, axis=0)
        if len(full_file_data) > 0:
            ak.to_parquet(
                full_file_data,
                run_config.output.replace(".parquet", f"_{file_index:03d}.parquet"),
                compression="ZSTD",
                compression_level=-7,
            )

    if track_count > 0:
        logging.info(f"Wrote out a total of {track_count:,} tracks across {file_index + 1} file(s).")
    else:
        logging.warning("No tracks were written out! Turn on logging to see why (-v)")




