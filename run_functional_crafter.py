#!/usr/bin/env python3
"""
Run Crafter with human controls using the functional environment.

This script demonstrates how to use the functional Crafter environment
with human input controls.
"""

import argparse
import numpy as np
import pygame

from crafter.functional_env import FunctionalEnv


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--area", nargs=2, type=int, default=(64, 64))
    parser.add_argument("--size", nargs=2, type=int, default=(1024, 1024))
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--length", type=int, default=10000)
    args = parser.parse_args()

    # Create functional environment
    env = FunctionalEnv(
        area=args.area, size=args.size, length=args.length, seed=args.seed
    )

    # Initialize pygame
    pygame.init()
    screen = pygame.display.set_mode(args.size)
    pygame.display.set_caption("Functional Crafter")
    clock = pygame.time.Clock()

    # Create initial state
    state = env.initial(episode=0)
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
                    action_name = env.action_names[action]
                    print(f"Action: {action_name}")

                    # Apply transition
                    state, obs, reward, done, info = env.transition(state, action, step)
                    step += 1

                    print(f"Step: {step}, Reward: {reward:.3f}")
                    print(f"Health: {info['inventory']['health']}")
                    print(f"Position: {info['player_pos']}")

                    if done:
                        print("Episode finished!")
                        state = env.initial(episode=1)  # Start new episode
                        step = 0

        # Render current state
        obs = env.render(state)

        # Convert to pygame surface
        obs = np.transpose(obs, (1, 0, 2))  # Transpose for pygame
        surface = pygame.surfarray.make_surface(obs)

        # Scale to window size
        scaled_surface = pygame.transform.scale(surface, args.size)

        # Display
        screen.blit(scaled_surface, (0, 0))
        pygame.display.flip()

        # Cap frame rate
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()
