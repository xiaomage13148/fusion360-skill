import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace as Object
import unittest
from unittest.mock import patch


def collection(*items):
    return Object(count=len(items), item=items.__getitem__)


def inspect(design):
    doc = Object(name="fixture", isSaved=True, isModified=False)
    app = Object(activeDocument=doc, activeProduct=design, version="fixture")
    states = {name + "FeatureHealthState": name for name in
              ("Healthy", "Warning", "Error", "Suppressed", "RolledBack", "Unknown")}
    fusion = Object(Design=Object(cast=lambda product: product),
                    DesignTypes=Object(ParametricDesignType="history"),
                    FeatureHealthStates=Object(**states))
    core = Object(Application=Object(get=lambda: app))
    modules = {"adsk": Object(core=core, fusion=fusion), "adsk.core": core, "adsk.fusion": fusion}
    path = Path(__file__).resolve().parents[1] / "fusion360-mcp-cad/scripts/inspect_design.py"
    spec = importlib.util.spec_from_file_location("inspect_design", path)
    script = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, modules), patch("builtins.print") as output:
        spec.loader.exec_module(script)
        script.run("")
        output.assert_called_once()
        return json.loads(output.call_args.args[0])


class InspectionTests(unittest.TestCase):
    def setUp(self):
        root = Object(name="root", occurrences=collection(Object()),
                      bRepBodies=collection(Object(isSolid=False, isVisible=True),
                                            Object(isSolid=True, isVisible=False),
                                            Object(isSolid=True, isVisible=True)),
                      sketches=collection(Object(isFullyConstrained=False)))
        self.design = Object(designType="direct", unitsManager=Object(defaultLengthUnits="in"),
                             activeComponent=root, rootComponent=root)

    def test_no_design_is_distinct_from_empty_model(self):
        report = inspect(None)
        self.assertEqual(report["status"], "no_active_design")
        self.assertNotIn("rootOnly", report)

    def test_direct_model_without_intent_or_timeline(self):
        report = inspect(self.design)
        self.assertIsNone(report["timeline"])
        self.assertEqual(report["intent"], "Unknown")
        self.assertEqual(report["rootOnly"], {
            "topLevelOccurrences": 1, "bRepBodies": 3, "solids": 2,
            "nonSolids": 1, "visibleSolids": 1, "sketches": 1, "fullyConstrainedSketches": 0,
        })

    def test_timeline_groups_and_warnings(self):
        self.design.designType = "history"
        self.design.timeline = collection(Object(isGroup=True),
            Object(isGroup=False, healthState="Warning", errorOrWarningMessage="check"),
            Object(isGroup=False, healthState="RolledBack"))
        self.design.timeline.markerPosition = 2
        result = inspect(self.design)["timeline"]
        self.assertEqual(result["states"], {"Group": 1, "Warning": 1, "RolledBack": 1})
        self.assertEqual(result["firstIssues"], [[1, "Warning", "check"]])
        self.assertEqual(result["marker"], 2)
