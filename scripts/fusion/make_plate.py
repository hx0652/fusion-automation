"""新建独立的 6061 底座。该入口不会保存或关闭已有文档。"""


def run(_context):
    app = c.Application.get()
    library = app.materialLibraries.itemById("C1EEA57C-3F56-45FC-B8CB-A9EC46A9994C")
    require(library is not None, "找不到该版材料库，请查询本机材料库")
    mat = library.materials.itemById("PrismMaterial-231")
    require(mat and "6061" in mat.name, "无法识别本机 6061 材料")
    doc = app.documents.add(c.DocumentTypes.FusionDesignDocumentType)
    require(doc and app.activeDocument == doc, "未能激活新设计")
    d = f.Design.cast(app.activeProduct)
    require(
        d and d.rootComponent.bRepBodies.count == 0 and d.parentDocument == doc,
        "新设计状态异常",
    )
    if d.designType != f.DesignTypes.ParametricDesignType:
        d.designType = f.DesignTypes.ParametricDesignType
    r = d.rootComponent
    spec = CONFIG["mm"]
    L, W, T, D, E, R = [v / 10 for v in plate_spec(spec)]
    P = c.Point3D.create
    val = c.ValueInput.createByString
    H = f.DimensionOrientations.HorizontalDimensionOrientation
    V = f.DimensionOrientations.VerticalDimensionOrientation
    for key, note in zip(
        (
            "PlateLength",
            "PlateWidth",
            "PlateThickness",
            "BoreDia",
            "EdgeOffset",
            "CornerRadius",
        ),
        ("长度", "宽度", "厚度", "通孔直径", "孔心边距", "四角半径"),
    ):
        p = d.userParameters.add(key, val(str(spec[key]) + " mm"), "mm", note)
        p.isFavorite = True

    def rectangle(offset, name):
        s = r.sketches.add(r.xYConstructionPlane)
        s.name = name
        start = P(offset, offset, 0) if offset else s.originPoint
        lines = s.sketchCurves.sketchLines.addTwoPointRectangle(
            start, P(L - offset, W - offset, 0)
        )
        for line in lines:
            if offset:
                line.isConstruction = True
            a, b = line.startSketchPoint.geometry, line.endSketchPoint.geometry
            if abs(a.y - b.y) < 1e-8:
                s.geometricConstraints.addHorizontal(line)
            else:
                s.geometricConstraints.addVertical(line)

        def corner(x, y):
            points = [
                q for q in s.sketchPoints if q.geometry.distanceTo(P(x, y, 0)) < 1e-7
            ]
            require(len(points) == 1, "草图角点不唯一")
            return points[0]

        pts = [corner(x, y) for x in (offset, L - offset) for y in (offset, W - offset)]

        def dimension(a, b, orient, x, y, expr):
            s.sketchDimensions.addDistanceDimension(
                a, b, orient, P(x, y, 0)
            ).parameter.expression = expr

        if offset:
            dimension(s.originPoint, pts[0], H, E / 2, -0.8, "EdgeOffset")
            dimension(s.originPoint, pts[0], V, -0.8, E / 2, "EdgeOffset")
        suffix = " - 2 * EdgeOffset" if offset else ""
        dimension(pts[0], pts[2], H, L / 2, W + 1, "PlateLength" + suffix)
        dimension(pts[0], pts[1], V, L + 1, W / 2, "PlateWidth" + suffix)
        require(s.isFullyConstrained, "矩形约束不完整")
        return s, pts

    outline, _ = rectangle(0, "01 底座轮廓")
    xs = r.features.extrudeFeatures
    ext = xs.addSimple(
        outline.profiles.item(0),
        val("PlateThickness"),
        f.FeatureOperations.NewBodyFeatureOperation,
    )
    ext.name = "02 底板拉伸"
    b = ext.bodies.item(0)
    b.name = "四孔安装底座 · 6061"
    b.material = mat
    s, pts = rectangle(E, "03 安装孔定位")
    holes = [s.sketchCurves.sketchCircles.addByCenterRadius(q, D / 2) for q in pts]
    s.sketchDimensions.addDiameterDimension(
        holes[0], P(E + D * 2, E + D * 2, 0)
    ).parameter.expression = "BoreDia"
    for circle in holes[1:]:
        s.geometricConstraints.addEqual(holes[0], circle)
    require(s.isFullyConstrained and s.profiles.count == 4, "预期四个完全约束的孔轮廓")
    profiles = c.ObjectCollection.create()
    for profile in s.profiles:
        profiles.add(profile)
    inp = xs.createInput(profiles, f.FeatureOperations.CutFeatureOperation)
    require(
        inp.setOneSideExtent(
            f.ThroughAllExtentDefinition.create(),
            f.ExtentDirections.PositiveExtentDirection,
        ),
        "无法指定贯穿范围",
    )
    xs.add(inp).name = "04 四孔贯穿切除"
    edges = c.ObjectCollection.create()
    for edge in b.edges:
        if not c.Line3D.cast(edge.geometry):
            continue
        a, z = edge.startVertex.geometry, edge.endVertex.geometry
        if (
            abs(abs(a.z - z.z) - T) < 1e-7
            and min(abs(a.x), abs(a.x - L)) < 1e-7
            and min(abs(a.y), abs(a.y - W)) < 1e-7
        ):
            edges.add(edge)
    require(edges.count == 4, "四条外侧竖边选择不唯一")
    fillets = r.features.filletFeatures
    inp = fillets.createInput()
    inp.edgeSetInputs.addConstantRadiusEdgeSet(edges, val("CornerRadius"), False)
    fillets.add(inp).name = "05 外轮廓圆角"
    s.isVisible = outline.isVisible = False
    require(d.computeAll(), "重建失败")
    app.activeViewport.fit()
    emit(dict(guard=identity(doc), result=inspect_plate(d, spec, True)))
