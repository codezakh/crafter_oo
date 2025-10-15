#!/usr/bin/env python3
"""
Run Crafter with human controls using the functional environment.

This script demonstrates how to use the functional Crafter environment
with human input controls.
"""

import argparse
import numpy as np
import pygame

from crafter_oo.functional_env import initial_state, observation
from crafter_oo.configurable import (
    MovementLaw,
    DieOnLavaLaw,
    PlayerAttackLaw,
    ZombieUpdateLaw,
    CollectMaterialLaw,
    UpdateLifeStatsLaw,
    CowMovementLaw,
)
from crafter_oo.state_export import WorldState
from crafter_oo import constants
import imageio
from typing import cast
from numpy.typing import ArrayLike

action_map = {
    "move_left": 0,
    "move_right": 1,
    "move_up": 2,
    "move_down": 3,
    "do": 4,
    "sleep": 5,
    "place_stone": 6,
    "place_table": 7,
    "place_furnace": 8,
    "place_plant": 9,
    "make_wood_pickaxe": 10,
    "make_stone_pickaxe": 11,
    "make_iron_pickaxe": 12,
    "make_wood_sword": 13,
    "make_stone_sword": 14,
    "make_iron_sword": 15,
    "noop": 16,
}

movement_law = MovementLaw()
die_on_lava_law = DieOnLavaLaw()
attack_law = PlayerAttackLaw()
zombie_update_law = ZombieUpdateLaw()
collect_material_law = CollectMaterialLaw()
update_life_stats_law = UpdateLifeStatsLaw()
cow_movement_law = CowMovementLaw()


def transition(state: WorldState, action: int) -> WorldState:
    str_action = constants.actions[action]

    laws = [
        movement_law,
        die_on_lava_law,
        attack_law,
        collect_material_law,
        zombie_update_law,
        cow_movement_law,
        update_life_stats_law,
    ]

    for law in laws:
        if law.scope(state, str_action):
            state, event = law.apply(state, str_action)

    return state


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--area", nargs=2, type=int, default=(64, 64))
    parser.add_argument("--size", nargs=2, type=int, default=(1024, 1024))
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--length", type=int, default=10000)
    args = parser.parse_args()

    # Initialize pygame
    pygame.init()
    screen = pygame.display.set_mode(args.size)
    pygame.display.set_caption("Functional Crafter")
    clock = pygame.time.Clock()

    # Create initial state
    state = initial_state(area=args.area)

    step = 0

    # Action mapping
    action_map = {
        pygame.K_w: 3,  # move_up
        pygame.K_s: 4,  # move_down
        pygame.K_a: 1,  # move_left
        pygame.K_d: 2,  # move_right
        pygame.K_SPACE: 5,  # do
        pygame.K_e: 6,  # sleep
        pygame.K_1: 7,  # place_stone
        pygame.K_2: 8,  # place_table
        pygame.K_3: 9,  # place_furnace
        pygame.K_4: 10,  # place_plant
        pygame.K_5: 11,  # make_wood_pickaxe
        pygame.K_6: 12,  # make_stone_pickaxe
        pygame.K_7: 13,  # make_iron_pickaxe
        pygame.K_8: 14,  # make_wood_sword
        pygame.K_9: 15,  # make_stone_sword
        pygame.K_0: 16,  # make_iron_sword
    }

    print("Functional Crafter Controls:")
    print("WASD: Move")
    print("SPACE: Do action")
    print("E: Sleep")
    print("1-4: Place objects")
    print("5-0: Craft items")
    print("ESC: Quit")

    frames: list[np.ndarray] = []

    running = True
    while running:
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in action_map:
                    action = action_map[event.key]

                    # Apply transition
                    state = transition(state, action)
                    step += 1

        # Render current state
        obs = observation(state, render_size=(128, 128))

        # Convert to pygame surface
        obs_transposed = np.transpose(obs, (1, 0, 2))  # Transpose for pygame
        surface = pygame.surfarray.make_surface(obs_transposed)

        # Scale to window size
        scaled_surface = pygame.transform.scale(surface, args.size)

        # Convert scaled surface back to numpy array for video frames
        scaled_array = pygame.surfarray.array3d(scaled_surface)
        scaled_array = np.transpose(scaled_array, (1, 0, 2))  # Transpose back to normal
        frames.append(scaled_array)

        # Display
        screen.blit(scaled_surface, (0, 0))
        pygame.display.flip()

        # Cap frame rate
        clock.tick(30)

    pygame.quit()

    imageio.mimsave("functional_crafter.mp4", cast(list[ArrayLike], frames), fps=30)


if __name__ == "__main__":
    main()
