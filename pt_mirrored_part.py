"""左右対称部品の形状を作る。"""
from build123d import Plane


def mirror_yz(part):
    return part.mirror(Plane.YZ)
