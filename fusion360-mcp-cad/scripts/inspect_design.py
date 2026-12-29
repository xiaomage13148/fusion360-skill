"""Run inside Fusion with readOnly=true. Inspect root geometry and timeline entries."""
import json

import adsk.core
import adsk.fusion


def root_summary(root):
    bodies = root.bRepBodies
    solid = visible_solid = 0
    for i in range(bodies.count):
        body = bodies.item(i)
        if body.isSolid:
            solid += 1
            if body.isVisible:
                visible_solid += 1
    sketches = root.sketches
    return {
        "topLevelOccurrences": root.occurrences.count,
        "bRepBodies": bodies.count,
        "solids": solid,
        "nonSolids": bodies.count - solid,
        "visibleSolids": visible_solid,
        "sketches": sketches.count,
        "fullyConstrainedSketches": sum(
            sketches.item(i).isFullyConstrained for i in range(sketches.count)
        ),
    }


def timeline_summary(timeline):
    states = adsk.fusion.FeatureHealthStates
    names = {getattr(states, key + "FeatureHealthState"): key
             for key in ("Healthy", "Warning", "Error", "Suppressed", "RolledBack", "Unknown")}
    counts = {}
    issues = []
    for i in range(timeline.count):
        item = timeline.item(i)
        state = "Group" if item.isGroup else names.get(item.healthState, "Unknown")
        counts[state] = counts.get(state, 0) + 1
        if state in ("Warning", "Error") and len(issues) < 5:
            issues.append([i, state, item.errorOrWarningMessage[:200]])
    return {"marker": timeline.markerPosition, "count": timeline.count,
            "states": counts, "firstIssues": issues}


def run(_context: str):
    app = adsk.core.Application.get()
    doc = app.activeDocument
    report = {"version": app.version, "document": doc.name if doc else None}
    if doc:
        report.update(isSaved=doc.isSaved, isModified=doc.isModified)
    design = adsk.fusion.Design.cast(app.activeProduct) if doc else None
    if not design:
        report["status"] = "no_active_design"
        print(json.dumps(report, ensure_ascii=False))
        return

    intents = getattr(adsk.fusion, "DesignIntentTypes", None)
    labels = {getattr(intents, key + "DesignIntentType"): key
              for key in ("Part", "Assembly", "Hybrid")} if intents else {}
    parametric = design.designType == adsk.fusion.DesignTypes.ParametricDesignType
    report.update(
        status="inspected",
        intent=labels.get(getattr(design, "designIntent", None), "Unknown"),
        parametric=parametric,
        lengthUnit=design.unitsManager.defaultLengthUnits,
        activeComponent=design.activeComponent.name if design.activeComponent else None,
        rootOnly=root_summary(design.rootComponent),
        timeline=timeline_summary(design.timeline) if parametric else None,
    )
    print(json.dumps(report, ensure_ascii=False))
