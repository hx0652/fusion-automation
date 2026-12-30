"""只读采样，范围限当前根组件及实例路径，不改变视图或时间线。"""


def run(_context):
    app = c.Application.get()
    doc = app.activeDocument
    info = dict(
        version=app.version,
        documents=app.documents.count,
        active=doc.name if doc else None,
    )
    if not doc:
        emit(info)
        return
    info.update(guard=identity(doc), modified=doc.isModified, saved=doc.isSaved)
    d = f.Design.cast(app.activeProduct)
    if not d:
        emit(dict(info, design=False))
        return
    r = d.rootComponent

    def page(items, fn, limit=30):
        return {
            "total": items.count,
            "shown": [fn(items.item(i)) for i in range(min(limit, items.count))],
            "truncated": items.count > limit,
        }

    parametric = d.designType == f.DesignTypes.ParametricDesignType
    info.update(
        design=True,
        units=d.unitsManager.defaultLengthUnits,
        parametric=parametric,
        active_component=d.activeComponent.name,
        root_bodies=page(r.bRepBodies, measure),
        root_sketches=page(
            r.sketches, lambda s: [s.name, s.isFullyConstrained, s.healthState]
        ),
        occurrences=page(r.allOccurrences, lambda o: o.fullPathName),
        parameters=page(d.userParameters, lambda p: [p.name, p.expression, p.unit]),
    )
    if parametric:
        issues = health(d)
        info.update(
            marker=d.timeline.markerPosition,
            timeline=page(d.timeline, lambda t: [t.name, t.healthState]),
            non_healthy=issues[:30],
            non_healthy_count=len(issues),
        )
    emit(info)
