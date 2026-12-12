"""Effets visuels ephemeres : gerbe de particules quand une cible est touchee."""

import math
import random
from dataclasses import dataclass

import pygame

from config.settings import COLORS

PARTICLE_LIFETIME = 0.5  # duree de vie d'une particule (s)
PARTICLE_SPEED = (220.0, 480.0)  # vitesse initiale min / max (px/s)
PARTICLE_RADIUS = 8.0  # rayon initial ; la particule retrecit jusqu'a disparaitre
PARTICLE_DRAG = 3.0  # freinage (par seconde) : la gerbe s'ouvre puis ralentit
# Gerbe d'une cible touchee, aux couleurs de la cible (jeu et demonstration)
HIT_BURST_COLORS = (COLORS["target"], COLORS["target_ring"], COLORS["highlight"])


@dataclass
class _Particle:
    """Petit disque lance depuis le point d'impact."""

    x: float
    y: float
    vx: float
    vy: float
    color: tuple[int, ...]
    age: float = 0.0


class ParticleBurst:
    """Ensemble des particules a l'ecran, mises a jour et dessinees a chaque image."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()
        self.particles: list[_Particle] = []

    def burst(self, x: float, y: float, colors: tuple[tuple[int, ...], ...], count: int = 24) -> None:
        """Lance une gerbe de particules depuis (x, y), dans toutes les directions.

        Args:
            x: Abscisse du point d'impact.
            y: Ordonnee du point d'impact.
            colors: Couleurs tirees au hasard pour chaque particule.
            count: Nombre de particules.
        """
        for i in range(count):
            # Angles repartis regulierement, legerement perturbes : gerbe homogene
            angle = 2 * math.pi * (i + self.rng.random() * 0.5) / count
            speed = self.rng.uniform(*PARTICLE_SPEED)
            self.particles.append(
                _Particle(x, y, math.cos(angle) * speed, math.sin(angle) * speed, self.rng.choice(colors))
            )

    def update(self, dt: float) -> None:
        """Deplace, freine et fait vieillir les particules ; retire les mortes."""
        slowdown = max(0.0, 1.0 - PARTICLE_DRAG * dt)
        for p in self.particles:
            p.age += dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= slowdown
            p.vy *= slowdown
        self.particles = [p for p in self.particles if p.age < PARTICLE_LIFETIME]

    def draw(self, surface: pygame.Surface) -> None:
        """Dessine les particules, de plus en plus petites avec l'age."""
        for p in self.particles:
            radius = PARTICLE_RADIUS * (1.0 - p.age / PARTICLE_LIFETIME)
            if radius >= 1:
                pygame.draw.circle(surface, p.color, (p.x, p.y), radius)
