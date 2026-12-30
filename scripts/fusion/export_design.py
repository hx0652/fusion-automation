"""导出当前设计。避免覆盖文件，区分单文件归档与外链项目。"""

import os


def run(_context):
    app, doc, d = target()
    paths = CONFIG["files"]
    if d.designType == f.DesignTypes.ParametricDesignType:
        require(d.timeline.markerPosition == d.timeline.count, "时间线未在末尾")
        require(not health(d), "有未通过健康检查的特征，需要先检查")
    if "f3d" in paths:
        require(
            not any(o.isReferencedComponent for o in d.rootComponent.allOccurrences),
            "含外部引用，需单独规划 F3Z 交付",
        )
    for filename in paths.values():
        if os.path.lexists(filename):
            raise FileExistsError(filename)
    mgr = d.exportManager
    makers = {
        "f3d": mgr.createFusionArchiveExportOptions,
        "step": mgr.createSTEPExportOptions,
    }
    for fmt, path in paths.items():
        require(app.activeDocument == doc, "活动文档已改变")
        options = makers[fmt](path)
        require(options and mgr.execute(options), "导出失败 " + fmt)
        size = os.path.getsize(path)
        require(size > 0, "空文件 " + fmt)
        emit(dict(exported=fmt, bytes=size))
