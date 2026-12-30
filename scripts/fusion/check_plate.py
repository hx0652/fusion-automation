def run(_context):
    app, doc, d = target()
    emit(inspect_plate(d, CONFIG["mm"], True))
