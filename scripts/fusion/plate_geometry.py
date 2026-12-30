"""左下角在原点、轴向为 +Z、平面外轮廓四角等半径的专用验收器。"""


def plate_spec(spec):
    return tuple(
        spec[k]
        for k in (
            "PlateLength",
            "PlateWidth",
            "PlateThickness",
            "BoreDia",
            "EdgeOffset",
            "CornerRadius",
        )
    )


def inspect_plate(d, spec, native):
    L, W, T, D, E, R = plate_spec(spec)
    root = d.rootComponent
    require(
        d.allComponents.count == 1 and root.bRepBodies.count == 1,
        "预期仅一个根组件实体",
    )
    b = root.bRepBodies.item(0)
    info = measure(b)
    require(info["solid"] and info["lumps"] == 1 and info["faces"] == 14, info)

    def check_mm(actual, expected):
        require(
            len(actual) == len(expected)
            and all(abs(a - b) <= 1e-5 for a, b in zip(actual, expected)),
            (actual, expected),
        )

    check_mm(info["min_mm"], [0, 0, 0])
    check_mm(info["max_mm"], [L, W, T])
    holes, rounds = [], []
    for face in b.faces:
        geom = c.Cylinder.cast(face.geometry)
        if geom is None:
            require(c.Plane.cast(face.geometry) is not None, "非平面或圆柱面")
            continue
        require(abs(abs(geom.axis.z) - 1) < 1e-8, "孔轴或圆角方向异常")
        # 即使孔半径等于圆角半径，也要区分整圆和局部圆弧。
        rings = [e.geometry for e in face.edges if c.Circle3D.cast(e.geometry)]
        arcs = [e.geometry for e in face.edges if c.Arc3D.cast(e.geometry)]
        if len(rings) == 2 and not arcs and face.isParamReversed:
            target, edges = holes, rings
        elif len(arcs) == 2 and not rings and not face.isParamReversed:
            target, edges = rounds, arcs
        else:
            raise ValueError("圆柱面边界或方向不符合本算例，需检查导入拓扑")
        check_mm(sorted(e.center.z * 10 for e in edges), [0, T])
        target.append([geom.origin.x * 10, geom.origin.y * 10, geom.radius * 10])
    for actual, margin, radius in [(holes, E, D / 2), (rounds, R, R)]:
        require(len(actual) == 4, actual)
        ordered = sorted(actual, key=lambda v: (v[0] > L / 2, v[1] > W / 2))
        expected = [
            (x, y, radius) for x in (margin, L - margin) for y in (margin, W - margin)
        ]
        for found, want in zip(ordered, expected):
            check_mm(found, want)
    exact = (L * W - (4 - math.pi) * R * R - math.pi * D * D) * T
    require(abs(info["volume_mm3"] - exact) <= 0.001, (info["volume_mm3"], exact))
    info.update(holes_xyr_mm=holes, corners_xyr_mm=rounds, analytic_mm3=exact)
    if native:
        require(d.designType == f.DesignTypes.ParametricDesignType, "无参数历史")
        require(
            d.timeline.count == 5 and d.timeline.markerPosition == 5 and not health(d),
            "时间线异常",
        )
        require(
            root.sketches.count == 2
            and all(s.isFullyConstrained for s in root.sketches),
            "草图未完全约束",
        )
        require(
            root.features.extrudeFeatures.count == 2
            and root.features.filletFeatures.count == 1,
            "特征数量异常",
        )
        cut = root.features.extrudeFeatures.item(1)
        require(
            cut.extentOne.objectType == f.ThroughAllExtentDefinition.classType(),
            "未贯穿",
        )
        require("6061" in info["material"], "请核实物理材料")
        require(d.userParameters.count == 6, "用户参数数目不符")
        for key, value in spec.items():
            par = d.userParameters.itemByName(key)
            require(
                par is not None
                and par.unit == "mm"
                and abs(par.value * 10 - value) < 1e-5,
                key,
            )
        info.update(features=[o.name for o in d.timeline], parameters_mm=spec)
    return info
