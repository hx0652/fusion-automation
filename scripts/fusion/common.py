"""以下函数运行在 Fusion 的内嵌 Python 中。"""

import json
import math
import adsk.core as c
import adsk.fusion as f


def require(condition, message):
    if not condition:
        raise ValueError(message)


def emit(data):
    print(json.dumps(data, ensure_ascii=False, allow_nan=False))


def identity(doc):
    # 归档副本可能沿用 creationId，绑定标题并单独排除重复文档。
    return doc.creationId + "|" + doc.name


def target():
    app = c.Application.get()
    doc = app.activeDocument
    require(doc and identity(doc) == CONFIG["guard"], "目标已切换或更名，请重新读取")
    require(
        sum(identity(other) == CONFIG["guard"] for other in app.documents) == 1,
        "存在同名同来源副本，先消除歧义",
    )
    d = f.Design.cast(app.activeProduct)
    require(d and d.parentDocument == doc, "请激活目标设计工作区")
    return app, doc, d


def measure(body):
    box = body.preciseBoundingBox
    return dict(
        name=body.name,
        solid=body.isSolid,
        lumps=body.lumps.count,
        faces=body.faces.count,
        min_mm=[x * 10 for x in box.minPoint.asArray()],
        max_mm=[x * 10 for x in box.maxPoint.asArray()],
        volume_mm3=body.volume * 1000,
        material=body.material.name,
    )


def health(d):
    return [
        dict(position=i + 1, name=o.name, state=o.healthState)
        for i, o in enumerate(d.timeline)
        if o.healthState != f.FeatureHealthStates.HealthyFeatureHealthState
    ]
