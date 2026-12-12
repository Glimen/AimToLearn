"""Geometrie des formes de cible : contours et test d'appartenance d'un point."""

import math
from typing import NamedTuple

STAR_INNER_RATIO = 0.45  # rayon des creux de l'etoile / rayon des pointes


class Area(NamedTuple):
    """Rectangle en coordonnees flottantes (x, y = coin haut-gauche)."""

    x: float
    y: float
    w: float
    h: float

    def contains(self, px: float, py: float) -> bool:
        """Indique si le point (px, py) est dans le rectangle."""
        return self.x <= px < self.x + self.w and self.y <= py < self.y + self.h


def shape_polygon(shape: str, cx: float, cy: float, size: float) -> list[tuple[float, float]]:
    """Calcule les sommets d'une forme polygonale centree en (cx, cy).

    Args:
        shape: "square", "triangle" ou "star" (le cercle n'est pas un polygone).
        cx: Abscisse du centre.
        cy: Ordonnee du centre.
        size: Taille de la forme (cote du carre, diametre du cercle circonscrit sinon).

    Returns:
        La liste des sommets dans l'ordre du contour.

    Raises:
        ValueError: Si la forme n'est pas polygonale ou inconnue.
    """
    r = size / 2
    if shape == "square":
        return [(cx - r, cy - r), (cx + r, cy - r), (cx + r, cy + r), (cx - r, cy + r)]
    if shape == "triangle":
        # Triangle equilateral pointe en haut (y descend a l'ecran, donc -90 deg = haut)
        angles = (-90, 30, 150)
        return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in angles]
    if shape == "star":
        # 10 sommets alternant pointes (rayon r) et creux (rayon r * ratio)
        points = []
        for i in range(10):
            radius = r if i % 2 == 0 else r * STAR_INNER_RATIO
            angle = math.radians(-90 + i * 36)
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
        return points
    raise ValueError(f"Forme non polygonale ou inconnue : {shape}")


def point_in_polygon(px: float, py: float, polygon: list[tuple[float, float]]) -> bool:
    """Test d'appartenance par lancer de rayon (fonctionne aussi pour l'etoile, non convexe).

    Args:
        px: Abscisse du point.
        py: Ordonnee du point.
        polygon: Sommets du polygone.

    Returns:
        True si le point est a l'interieur.
    """
    inside = False
    j = len(polygon) - 1
    for i, (xi, yi) in enumerate(polygon):
        xj, yj = polygon[j]
        # Le rayon horizontal partant du point croise-t-il l'arete (i, j) ?
        if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def contains_point(shape: str, cx: float, cy: float, size: float, px: float, py: float) -> bool:
    """Indique si le point (px, py) est dans la forme centree en (cx, cy).

    Args:
        shape: "circle", "square", "triangle" ou "star".
        cx: Abscisse du centre de la forme.
        cy: Ordonnee du centre de la forme.
        size: Taille de la forme.
        px: Abscisse du point teste.
        py: Ordonnee du point teste.

    Returns:
        True si le point est dans la forme.
    """
    if shape == "circle":
        return math.hypot(px - cx, py - cy) <= size / 2
    return point_in_polygon(px, py, shape_polygon(shape, cx, cy, size))


def distance_to_segment(px: float, py: float, a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance du point (px, py) au segment [a, b].

    Args:
        px: Abscisse du point.
        py: Ordonnee du point.
        a: Premiere extremite du segment.
        b: Seconde extremite du segment.

    Returns:
        La distance en pixels.
    """
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    if length2 == 0:
        return math.hypot(px - a[0], py - a[1])
    # Projection du point sur la droite, bornee aux extremites du segment
    t = min(max(((px - a[0]) * dx + (py - a[1]) * dy) / length2, 0.0), 1.0)
    return math.hypot(px - (a[0] + t * dx), py - (a[1] + t * dy))


def distance_to_polyline(px: float, py: float, points: list[tuple[float, float]]) -> float:
    """Distance du point (px, py) a une ligne brisee (au moins deux points).

    Args:
        px: Abscisse du point.
        py: Ordonnee du point.
        points: Sommets de la ligne brisee, dans l'ordre.

    Returns:
        La distance au segment le plus proche.
    """
    return min(distance_to_segment(px, py, a, b) for a, b in zip(points, points[1:]))


def circle_touches_area(cx: float, cy: float, radius: float, area: Area) -> bool:
    """Indique si un disque touche un rectangle (comme une selection au lasso).

    Args:
        cx: Abscisse du centre du disque.
        cy: Ordonnee du centre du disque.
        radius: Rayon du disque.
        area: Rectangle.

    Returns:
        True si le disque et le rectangle se chevauchent.
    """
    # Point du rectangle le plus proche du centre
    nx = min(max(cx, area.x), area.x + area.w)
    ny = min(max(cy, area.y), area.y + area.h)
    return math.hypot(cx - nx, cy - ny) <= radius
