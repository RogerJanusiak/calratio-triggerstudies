from pathlib import Path
import yaml,uproot,numpy as np
from func_adl import func_adl_callable
from func_adl_servicex_xaodr25 import FuncADLQueryPHYS
from func_adl_servicex_xaodr25.trigger import _add_decision_tool
from servicex import dataset,deliver
from servicex.servicex_client import ServiceXClient
cache = Path(ServiceXClient().config.cache_path)
print("Using", cache, flush=True)
assert cache.is_dir() and cache == Path(yaml.safe_load((Path.home()/"Documents/servicex.yaml").read_text())["cache_path"])
s = yaml.safe_load(Path("samples.yaml").read_text())["samples"]["run3"]["daod"]
def decision_processor(stream,call):
 return _add_decision_tool(stream.MetaData({
 "metadata_type":"add_cpp_function","name":"decision","include_files":["TrigDecisionTool/ChainGroup.h"],
 "arguments":["item"],
 "code":["auto group = m_trigDec->getChainGroup(item);","int bit = group->getListOfTriggers().empty() ? -1 : int(m_trigDec->isPassed(item));"],
 "result_name":"bit","return_type":"int"})),call
@func_adl_callable(decision_processor)
def decision(item:str)->int: ...
query = FuncADLQueryPHYS().Select(lambda e: {
    "llps": e.TruthParticles("TruthBSMWithDecayParticles").Where(
        lambda p: p.absPdgId() == 35 and p.hasDecayVtx()
    ),
    "mu": e.EventInfo("EventInfo").averageInteractionsPerCrossing(),
    "run": e.EventInfo("EventInfo").runNumber(),
    "event": e.EventInfo("EventInfo").eventNumber(),
}).Select(lambda e: {
    "mu": e.mu,
    "run": e.run,
    "event": e.event,
    "pt": [p.pt() / 1000.0 for p in e.llps],
    "eta": [p.eta() for p in e.llps],
    "lxy": [p.decayVtx().perp() for p in e.llps],
    "l1j": decision("L1_jJ160"),
    "l140": decision("L1_eTAU40HT"),
    "l160": decision("L1_eTAU60HM"),
    "jJ160": decision("HLT_j30_CLEANllp_momemfrac006_calratio_L1jJ160"),
    "eTAU40HT": decision("HLT_j30_CLEANllp_momemfrac006_calratio_L1eTAU40HT"),
    "eTAU60HM": decision("HLT_j30_CLEANllp_momemfrac006_calratio_L1eTAU60HM"),
})
signals = {"DAOD_CLEAN_stages_" + did.split(".")[1]: did for did in s["signal"] if did.split(".")[1] != "537567"}
spec = {"Sample": [
    {"Name": name, "Dataset": dataset.Rucio(did), "Query": query}
    for name, did in signals.items()
]}
files = deliver(spec, fail_if_incomplete=True, return_exceptions=False)
