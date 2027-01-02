from pathlib import Path


COLOR_CYCLE = """<style>
@keyframes palette-cycle {
    from { filter:hue-rotate(0deg) }
    to { filter:hue-rotate(360deg) }
}
.palette { animation:palette-cycle 24s linear infinite }
@media(prefers-reduced-motion:reduce) { .palette { animation:none } }
</style>"""


def write_panel(name, svg):
    root_end = svg.index(">") + 1
    closing = svg.rindex("</svg>")
    animated = svg[:root_end] + COLOR_CYCLE + '<g class="palette">' + svg[root_end:closing] + "</g>" + svg[closing:]
    Path(f"assets/{name}.svg").write_text(animated, encoding="utf-8")
    static = svg.replace("<style>", "<style>@media all { * { animation:none!important } }", 1)
    Path(f"assets/{name}-static.svg").write_text(static, encoding="utf-8")
