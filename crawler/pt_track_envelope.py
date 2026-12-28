"""クローラ履帯の簡略外形。単位 mm。"""
from build123d import Face, extrude


def build_track_envelope(layout, width):
    return extrude(Face(layout["track_outer_line"], [layout["track_outline"]]), amount=width)
