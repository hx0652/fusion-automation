"""仅用于本算例。检查新导入副本，成功时仅关闭这些未修改的检查副本。"""


def run(_context):
    app, original, d = target()
    spec = CONFIG["mm"]
    inspect_plate(d, spec, True)
    mgr = app.importManager
    for fmt, filename in CONFIG["files"].items():
        before = list(app.documents)
        opts = (
            mgr.createFusionArchiveImportOptions(filename)
            if fmt == "f3d"
            else mgr.createSTEPImportOptions(filename)
        )
        doc = mgr.importToNewDocument(opts)
        require(
            doc and doc not in before and app.activeDocument == doc,
            "导入没有创建独立活动文档",
        )
        copy = f.Design.cast(doc.products.itemByProductType("DesignProductType"))
        require(copy is not None, "导入结果缺少设计")
        info = inspect_plate(copy, spec, fmt == "f3d")
        if fmt == "f3d":
            tl = copy.timeline
            for position, count in [(2, 6), (4, 10), (5, 14)]:
                tl.markerPosition = position
                require(
                    tl.markerPosition == position
                    and copy.rootComponent.bRepBodies.item(0).faces.count == count,
                    "历史回放失败",
                )
            inspect_plate(copy, spec, True)
        emit(dict(verified=fmt, result=info))
        require(doc == app.activeDocument and doc not in before, "文档已切换，保留副本")
        require(doc.close(False), "检查副本未关闭")
    original.activate()
    require(app.activeDocument == original, "未回到源文档")
