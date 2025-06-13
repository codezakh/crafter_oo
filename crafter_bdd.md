#### 1. Movement
- Four directions
- Facing logic
- Movement restrictions (walkable/blocked tiles, lava)
- Lavacide on walking onto lava

#### 2. 'Do' Action
- Interacting with objects (plant, mob, fence)
- Damage calculations for each entity type (sword bonuses, etc.)
- Eating, fence recovery, etc.
- Collecting from terrain (material requirements, random sapling probability, thirst reset, etc.)

#### 3. Sleep
- Stat gains, waking logic, energy/fatigue edge conditions
- Wake-up triggers

#### 4. Placing Objects
- Each type (stone/table/furnace/plant)
- Inventory requirements, placement restrictions, object/material distinction

#### 5. Crafting
- Each tool/weapon
- Nearby requirements, resource costs

---

### II. Player State

#### 1. Inventory
- Item types, init values, min/max handling
- Resource changes (gain, spend, clamp)

#### 2. Survival Stats
- Health, food, drink, energy
- Hunger/thirst/fatigue tick rules, health regen/degen, sleeping effects
- Fatigue bounds edge cases

#### 3. Facing & Directional Logic

#### 4. Achievement System
- Unlocking trigger/event for all 22 types, uniqueness per episode
- BDD for each case

---

### III. World Generation

#### 1. Terrain/Materials
- Placement logic for each material (coal, iron, diamond, water, sand, lava, etc.)
- Noise/random-based rules

#### 2. Object Generation
- Cow, Zombie, Skeleton spawn circumstances (distance from player, material, probability, etc.)
- Plant/fence spawn by placement

---

### IV. Entities & AI

#### 1. Player (covered in I/II)
#### 2. Cow
- Random movement, dampening, health, object removal

#### 3. Zombie
- Pursuit AI, damage rules, sleeping interaction, spawn/despawn logic, cooldown

#### 4. Skeleton
- Ranged attack, movement, arrow spawn, reload, spawn/despawn rules

#### 5. Arrow
- Movement, hit rules, walkable/path interaction, arrow removal, object hit, material change on hit

#### 6. Plant/Fence
- Growth, ripeness, removal by entities, health decrease

---

### V. Game System/Engine

#### 1. World Map/Chunking
- Object/material placement/removal/move
- Chunk balance and visiblity

#### 2. Views
- Local, Item, Semantic, (global/uncover are pass)

#### 3. Time/Daylight
- Passage, daylight pattern, effects

#### 4. Mob Balance Rules
- Per-chunk balancing
- Target numbers for entities, random selection

#### 5. Step Processing
- Tick order, step/episode end, dead/over

#### 6. Rendering/Observation
- Output types, concatenation rules

---

### VI. BDD-Unsuitable/Technical Rules

- Texture handling
- Serialization/output
- Stat/video/episode recording and file naming format
- Gym interface compliance

---



### 1. Movement

**Relevant code:**
- `crafter/objects.py` – class Player (and superclass Object), methods: `.move()`, `._move()`, `.is_free()`
- `crafter/data.yaml` – `walkable` materials list

#### BDD Scenarios

```gherkin
Feature: Player movement

  Background:
    Given the game has started
    And the player is at position (x, y)
    And the player has facing direction stored as (dx, dy)
    And walkable tiles are in [grass, path, sand, lava]

  Scenario: Move left to a walkable, empty tile
    Given tile (x-1, y) exists and is of type grass
    And it contains no object
    When the player takes action "move_left"
    Then the player's position is updated to (x-1, y)
    And the player's facing is set to (-1, 0)

  Scenario: Move right into an occupied tile
    Given tile (x+1, y) contains an object
    When the player takes action "move_right"
    Then the player's position does not change

  Scenario: Move up into an unwalkable tile
    Given tile (x, y-1) exists and is of type stone
    When the player takes action "move_up"
    Then the player's position does not change

  Scenario: Move down into lava
    Given tile (x, y+1) is of type lava and unoccupied
    When the player takes action "move_down"
    Then the player's position is updated to (x, y+1)
    And the player's health is set to 0

  Scenario: Facing direction is set before movement
    Given the player was previously facing any direction
    When the player takes action "move_left"
    Then the player's facing is set to (-1, 0) before moving
```

**Code attribution:**
- Facing handled in `Player._move()`
- Movement and terrain collision in `Object.move()` and `.is_free()`
- Lava death in `Player._move()`  
  (`if self.world[self.pos][0] == 'lava': self.health = 0`)


---

### 2. 'Do' Action

**Relevant code:**
- `crafter/objects.py` – class Player, method `update()`, `._do_object()`, `._do_material()`
- `crafter/constants.py` + `data.yaml` (collect/achievements/rewards table)

#### BDD Scenarios

```gherkin
Feature: Player interaction ('do' action)

  Scenario Outline: Interacting with objects
    Given the player is facing an object of type <object>
    And the player takes action "do"
    Then <result> occurs

    Examples:
      | object    | result                                                                           |
      | Plant     | If plant.ripe == True, plant.grown is set to 0, player.food += 4, player.achievements['eat_plant'] += 1 |
      | Fence     | Fence is removed from the world, player.fence += 1, player.achievements['collect_fence'] += 1 |
      | Zombie    | Zombie.health -= <damage>, if <=0, remove and player.achievements['defeat_zombie'] +=1|
      | Skeleton  | Skeleton.health -= <damage>, if <=0, remove and player.achievements['defeat_skeleton'] +=1|
      | Cow       | Cow.health -= <damage>, if <=0, remove and player.food += 6, player.achievements['eat_cow'] +=1, player._hunger = 0|

  Scenario: Do action with no object (material interaction)
    Given the player is facing a tile of type <material> and takes action "do"
    Then the following rules apply:
      | Material | Requires | Leaves as | Probability | On success grants          | Achievement            |
      |----------|----------|-----------|-------------|---------------------------|------------------------|
      | tree     | None     | grass     | 100%        | wood+=1                   | collect_wood           |
      | stone    | wood_pickaxe>=1| path| 100%        | stone+=1                  | collect_stone          |
      | coal     | wood_pickaxe>=1| path| 100%        | coal+=1                   | collect_coal           |
      | iron     | stone_pickaxe>=1| path| 100%       | iron+=1                   | collect_iron           |
      | diamond  | iron_pickaxe>=1| path| 100%        | diamond+=1                | collect_diamond        |
      | water    | None     | water     | 100%        | drink+=1, player._thirst=0| collect_drink          |
      | grass    | None     | grass     |  10%        | sapling+=1                | collect_sapling        |

    And requirements not met mean the action fails with no effect

  Scenario: Drinking water resets thirst
    Given the player has any thirst counter > 0
    And the player does action "do" facing water
    Then the player's internal _thirst counter is set to 0

  Scenario: Random chance applies for grass-sapling collection
    Given the player uses "do" on grass
    Then sapling is only collected with probability 10%

  Scenario: Achievements granted only when collecting an item
    When the player gains an item type X by "do"
    Then player.achievements['collect_X'] += 1

  Scenario: Using "do" on anything not in collectables/materials has no effect
    When the player "do"s facing sand/path/table/furnace/lava/other
    Then inventory and achievements are unchanged

  Scenario: Swords increase object damage
    Given the player has swords in the inventory
    When the player does "do" on an enemy
    Then damage = max([1, wood_sword>=1 then 2, stone_sword>=1 then 3, iron_sword>=1 then 5])
    And this value is subtracted from the target health
```

**Code attribution:**
- `Player.update`, `._do_object()`, `._do_material()`
- Material interaction rules: data.yaml "collect", parsed via `constants.collect`
- Sword damage: `._do_object()` (damage calculation)
- Randomness: `if self.random.uniform() <= info.get('probability', 1)`


---

### 3. Sleep

**Relevant code:**
- `crafter/objects.py` – class Player, `update()`, `_update_life_stats()`, `_degen_or_regen_health()`, `_wake_up_when_hurt()`

#### BDD Scenarios

```gherkin
Feature: Player sleep

  Scenario: Initiating sleep with less than max energy
    Given the player has energy < max and is not sleeping
    When the player takes action sleep
    Then player.sleeping == True

  Scenario: Sleeping restores energy and alters stat ticks
    Given the player is sleeping
    Then on each update:
      | hunger increment  | = 0.5 |
      | thirst increment  | = 0.5 |
      | fatigue decrement | = min(fatigue - 1, 0)|
      | if fatigue < -10, energy += 1, fatigue = 0 |
      | if hunger > 25, food -= 1, hunger = 0 |
      | if thirst > 20, drink -= 1, thirst = 0 |

  Scenario: Achieving wake_up by sleeping to max energy
    Given player is sleeping and inventory['energy'] == max
    When update is called
    Then player.sleeping becomes False
    And player.achievements['wake_up'] += 1

  Scenario: Woken up when damaged
    When player is sleeping and loses health
    Then sleeping is set to False

  Scenario: Fall asleep only if not at max energy
    Given energy == max
    When player attempts to sleep
    Then sleeping remains False

  Scenario: Health regen/degen is increased during sleep
    Given player is sleeping and has all necessities (food > 0, drink > 0, energy > 0 or sleeping)
    Then on each update, player._recover increases by 2 (vs 1 when awake)
    And when player._recover > 25: health += 1, _recover = 0
    And when < -15: health -= 1, _recover = 0
```

**Code attribution:**
- Sleep triggering: `Player.update`, action == 'sleep'; check: `self.inventory['energy'] < constants.items['energy']['max']`
- Wake-up: `self.sleeping = False` on max energy or being hurt (`_wake_up_when_hurt`)
- Stat increment details: `_update_life_stats`, `_degen_or_regen_health`


---

### 4. Placing Objects

**Relevant code:**
- `crafter/objects.py` – class Player, `._place()`
- `crafter/data.yaml` – "place" section

#### BDD Scenarios

```gherkin
Feature: Placing objects

  Scenario Outline: Place action generic logic
    Given the player faces tile (x', y')
    And the player attempts to place <object>
    Then if all are true:
      - No object occupies (x', y')
      - Tile underneath is in the "where" list for <object>
      - Has sufficient items named in <object>.uses
    Then:
      - For each item in uses, item count -= amount
      - If type == material: (x', y')'s material is set to object name
      - If type == object: create instance of correct class (Plant, Fence) at (x', y')
      - player.achievements['place_<object>'] += 1

    Examples:
      | object | type     | uses         | where                  | class  |
      | stone  | material | stone:1      | grass, sand, path, ... | None   |
      | table  | material | wood:2       | grass, sand, path      | None   |
      | furnace| material | stone:4      | grass, sand, path      | None   |
      | plant  | object   | sapling:1    | grass                  | Plant  |

  Scenario: Placing fails for insufficient resources or bad terrain or occupied
    When requirements are not met
    Then action has no effect
```

**Code attribution:**
- Placement: `Player._place()`
- Terrain and inventory requirements: checked via `info['where']` and `info['uses']`
- Plant/fence class mapping, type logic: `info['type']`; only plant/fence are object type


---

### 5. Crafting (Make)

**Relevant code:**
- `crafter/objects.py` – class Player, `._make()`
- `crafter/data.yaml` – "make" section

#### BDD Scenarios

```gherkin
Feature: Crafting items

  Scenario Outline: Crafting requirements and results
    Given the player wants to craft <item>
    When all are true:
      - Player inventory satisfies all "uses" for <item>
      - At least one of the "nearby" required utility objects is within distance 1 cell (table, or table/furnace for iron gear)
    Then:
      - For each item in uses, inventory[item] -= uses[item]
      - inventory[<item>] += gives (normally 1)
      - achievements['make_<item>'] += 1

    Examples:
      | item         | uses            | nearby           | gives | achievements        |
      | wood_pickaxe | wood:1          | table            | 1     | make_wood_pickaxe   |
      | stone_pickaxe| wood:1,stone:1  | table            | 1     | make_stone_pickaxe  |
      | iron_pickaxe | wood:1,coal:1,iron:1| table,furnace | 1    | make_iron_pickaxe   |
      | wood_sword   | wood:1          | table            | 1     | make_wood_sword     |
      | stone_sword  | wood:1,stone:1  | table            | 1     | make_stone_sword    |
      | iron_sword   | wood:1,coal:1,iron:1| table,furnace | 1    | make_iron_sword     |

  Scenario: Crafting fails if requirements not met (inventory or no utility nearby)
    When any requirement is missing
    Then action does nothing
```

**Code attribution:**
- All logic: `Player._make()`
- Supplies checked, nearby checked via `self.world.nearby(self.pos, 1)`, gives/achievement logic in final lines

---

**Next:**

I will continue with Player State (inventory, stats, and achievement system) and then move on to World Generation, Entities/AI, System/Engine rules, and Achievement BDDs.


### 1. Inventory

**Relevant code:**  
- `crafter/data.yaml` — `items` section (names, min/max, initial)  
- `crafter/objects.py` — `Player.__init__`, all inventory usage/modification throughout methods

#### BDD Scenarios

```gherkin
Feature: Inventory initialization, limits, and updates

  Scenario: Initial inventory values
    Given the game starts
    Then for each item defined in data.yaml under items:
      - player.inventory[item] == initial

  Scenario: Maximum and minimum inventory enforcement (clamping)
    Given a collection or crafting or other event tries to set inventory[name] above max
    Then inventory[name] is set to max
    Given an event tries to set inventory[name] below 0
    Then inventory[name] is set to 0

  Scenario: Resource collection and update
    When the player collects a resource or crafts, places, or uses an item
    Then the inventory is increased or decreased accordingly
    (consumes for crafting/placing, increases from collection)

  Scenario: Health in inventory is bounded
    When the player's health is changed
    Then health cannot fall below 0 (death), and cannot exceed items['health'].max

  Scenario: All inventory state is clamped after updates and before critical checks
    When the inventory is changed as part of update()
    Then values for each name are limited to [0, max]
```

**Code attribution:**  
- Initialization: `Player.__init__`  
- Clamp after stat update: `Player.update()`:  
  ```python
  for name, amount in self.inventory.items():
      maximum = constants.items[name]['max']
      self.inventory[name] = max(0, min(amount, maximum))
  ```
- Health clamping is included because health is kept in inventory['health'].


---

### 2. Survival Stats (Health, Food, Drink, Energy, Fatigue, etc.)

**Relevant code:**  
- `crafter/objects.py` — 
  - `Player.__init__` (private counters)
  - `_update_life_stats()`
  - `_degen_or_regen_health()`
  - `_wake_up_when_hurt()`
  - referenced by `Player.update()`
  - death: `self.health = 0` (see movement and combat too)

#### BDD Scenarios

```gherkin
Feature: Hunger, thirst, energy, and health mechanics

  Scenario: Hunger increases each step, faster when awake
    When the player is awake and update is called
    Then player._hunger increases by 1
    When sleeping, increases by 0.5

  Scenario: Hunger causes food to be consumed
    When player._hunger > 25
    Then player._hunger is set to 0
    And inventory['food'] -= 1 (if food > 0)

  Scenario: Thirst increases each step, faster when awake
    When the player is awake and update is called
    Then player._thirst increases by 1
    When sleeping, by 0.5

  Scenario: Thirst causes drink to be consumed
    When player._thirst > 20
    Then player._thirst is set to 0
    And inventory['drink'] -= 1 (if drink > 0)

  Scenario: Fatigue changes on each update
    When player is sleeping
      Then fatigue = min(fatigue - 1, 0)
    When awake
      Then fatigue += 1

  Scenario: Fatigue gain/loss causes energy changes at edges
    When fatigue < -10
      Then fatigue is set to 0
      And inventory['energy'] += 1
    When fatigue > 30
      Then fatigue is set to 0
      And inventory['energy'] -= 1

  Scenario: Health regeneration if food, drink, and energy > 0 (or sleeping is True for energy)
    When inventory['food'] > 0 and inventory['drink'] > 0 and (inventory['energy'] > 0 or sleeping is True)
      Then player._recover increases by 2 (if sleeping) or 1 (if awake)
    When player._recover > 25
      Then _recover = 0 and health increases by 1 (up to max)
  
  Scenario: Health degeneration if missing any necessity
    When any of [food == 0, drink == 0, energy == 0 and not sleeping]
      Then _recover decreases by 0.5 (if sleeping) or 1 (if awake)
    When player._recover < -15
      Then _recover = 0 and health decreases by 1 (down to 0)

  Scenario: Sleep interrupted when health is lost
    When player's health drops (after update)
      Then sleeping = False

  Scenario: Death on health <= 0
    When health <= 0
      Then player is dead (used by env.py to end episode or restrict actions)
```

**Code attribution:**  
- Hunger/thirst/fatigue math: `_update_life_stats()`
- Health logic: `_degen_or_regen_health()`
- Wake up on damage: `_wake_up_when_hurt()`
- All called in `Player.update()`

---

### 3. Facing & Directional Logic

**Relevant code:**  
- `crafter/objects.py` — `Player._move()`, attribute `facing`

#### BDD Scenarios

```gherkin
Feature: Player facing direction

  Scenario: Facing is set upon movement
    When the player performs a movement action
      Then facing direction is set to match movement direction

  Scenario: Facing persists between actions if player does not move
    When the player remains stationary (e.g., acts or uses sleep/other)
      Then facing is unchanged

  Scenario: Facing determines which object/tile is acted upon
    When player uses action 'do', place, or other directional effect
      Then the action targets the tile adjacent to (pos + facing)
```

**Code attribution:**  
- `Player._move()`, `Player.update()` – sets and uses `self.facing`

---

### 4. Achievement System

**Relevant code:**  
- `crafter/data.yaml` – `achievements` list  
- Logic for updates: throughout `Player._do_object()`, `._do_material()`, `._place()`, `._make()`, `update()` for 'wake_up', etc.; also tracked and exposed in `Env.step()` and info dict

#### BDD Scenarios

```gherkin
Feature: Achievements

  Scenario: Achievement is only granted when specific event occurs
    When the player performs an action corresponding to the achievement event
      Then player.achievements[X] += 1 (typically only once per episode)

  Scenario: Achievements are tracked per-episode
    When player resets (Env.reset())
      Then player.achievements for this episode are reset to 0

  Scenario: Each of the 22 achievements is triggered by its unique event
    Given:
      | Achievement        | Event Type         | Trigger Detail                                  |
      |--------------------|--------------------|-------------------------------------------------|
      | collect_coal       | Collect            | Collect coal from tile via 'do'                 |
      | collect_diamond    | Collect            | Collect diamond from tile via 'do'              |
      | collect_drink      | Collect            | Drink water via 'do'                            |
      | collect_iron       | Collect            | Collect iron from tile via 'do'                 |
      | collect_sapling    | Collect (probabilistic) | Collect sapling from grass tile via 'do'        |
      | collect_stone      | Collect            | Collect stone from tile via 'do'                |
      | collect_wood       | Collect            | Collect wood from tree via 'do'                 |
      | defeat_skeleton    | Combat             | Defeat skeleton with do/combat                  |
      | defeat_zombie      | Combat             | Defeat zombie with do/combat                    |
      | eat_cow            | Combat             | Defeat (kill) cow, and eat automatically        |
      | eat_plant          | Plant harvest      | Harvest ripe plant with 'do'                    |
      | make_iron_pickaxe  | Craft              | Craft iron pickaxe with 'make_iron_pickaxe'     |
      | make_iron_sword    | Craft              | Craft iron sword with 'make_iron_sword'         |
      | make_stone_pickaxe | Craft              | Craft stone pickaxe                             |
      | make_stone_sword   | Craft              | Craft stone sword                               |
      | make_wood_pickaxe  | Craft              | Craft wood pickaxe                              |
      | make_wood_sword    | Craft              | Craft wood sword                                |
      | place_furnace      | Place              | Place furnace                                   |
      | place_plant        | Place              | Place plant                                     |
      | place_stone        | Place              | Place stone                                     |
      | place_table        | Place              | Place table                                     |
      | wake_up            | Sleep/recover      | Recover full energy by sleeping                 |
```

**Code attribution:**  
- Event increment: everywhere `player.achievements[...]+=1` (see *all* action methods)
- Exposure in env: `Env.step()` adds achievements to info  
- List of names: `data.yaml` and `Player.__init__`


### 1. Terrain/Materials Generation

**Relevant code:**  
- `crafter/worldgen.py` — `generate_world()`, `_set_material()`  
- Terrain and resource rules in `_set_material`: material placement logic involving distance from player, simplex/perlin noise, and random variables.
- Material list in `crafter/data.yaml` under `materials`
- Walkable in `data.yaml` as well

#### BDD Scenarios

```gherkin
Feature: World terrain and resource generation

  Scenario: Center region (close to player) is always grass
    Given (x, y) is within radius from player start
    When generating the world
    Then world[x, y] is set to 'grass'

  Scenario: Stone region materials
    Given position (x, y) where mountain > 0.15
    When mountain > 0.3 and simplex(x, y, 6, 7) > 0.15
      Then 'path' (cave)
    When simplex(2x, y/5, 7, 3) > 0.4
      Then 'path' (horizontal tunnel, tunnels[x,y]=True)
    When simplex(x/5, 2y, 7, 3) > 0.4
      Then 'path' (vertical tunnel, tunnels[x, y]=True)
    When simplex(x, y, 1, 8) > 0 and uniform()>0.85
      Then 'coal'
    When simplex(x, y, 2, 6) > 0.4 and uniform()>0.75
      Then 'iron'
    When mountain > 0.18 and uniform()>0.994
      Then 'diamond'
    When mountain > 0.3 and simplex(x, y, 6, 5) > 0.35
      Then 'lava'
    Else
      Then 'stone'

  Scenario: Sand and water placement
    When 0.25 < water <= 0.35 and simplex(x, y, 4, 9) > -0.2
      Then 'sand'
    When 0.3 < water
      Then 'water'

  Scenario: Grassland region, tree placement
    When else
      If simplex(x, y, 5, 7)>0 and uniform()>0.8
        Then 'tree'
      Else
        Then 'grass'

  Scenario: All other tiles outside area are left as default (None/material value)
```

**Code attribution:**  
- `_set_material()` in `worldgen.py`
- Material names and walkable in `data.yaml`


---

### 2. Object Generation and Placement

**Relevant code:**  
- `crafter/worldgen.py` — `_set_object()`
- Spawns cows, zombies, skeletons based on tile type, distance from player, and random probability.

#### BDD Scenarios

```gherkin
Feature: Object spawning on map generation

  Scenario: Cows spawn rarely on grass, not too close to player
    Given material at (x, y) is 'grass', dist((x, y), player) > 3, uniform()>0.985
    Then add Cow at (x, y)

  Scenario: Zombies spawn far from player, anywhere (rare)
    Given dist((x, y), player) > 10, uniform()>0.993
    Then add Zombie at (x, y)

  Scenario: Skeleton spawns on path in tunnels
    Given material at (x, y) is 'path', tunnels[x, y]==True, uniform()>0.95
    Then add Skeleton at (x, y)

  Scenario: No objects are added except for rules above during worldgen
    When none of the above conditions are met
    Then tile receives no object at generation
```

**Code attribution:**  
- `_set_object()` in `worldgen.py`

---

## IV. Entities & AI

### 1. Cow

**Relevant code:**  
- `crafter/objects.py` — class Cow, `update()`

#### BDD Scenarios

```gherkin
Feature: Cow behavior

  Scenario: Cow moves randomly
    When Cow.update() is called
      If random.uniform()<0.5
        Then Cow attempts to move in a random direction

  Scenario: Cow is removed from world if health <= 0
    When Cow.health <= 0
      Then Cow is removed from the world
```

**Code attribution:**  
- `Cow.update()`


---

### 2. Zombie

**Relevant code:**  
- `crafter/objects.py` — class Zombie, `update()`
- Health, pursuit, attack rules; also see spawn/despawn in balance logic

#### BDD Scenarios

```gherkin
Feature: Zombie AI

  Scenario: Zombie is removed at zero health
    When Zombie.health <= 0
      Then Zombie is removed from the world

  Scenario: Zombie pursues player if nearby
    If distance <= 8 and random.uniform() < 0.9
      Then Zombie moves toward the player (on main or minor axis, random 0.8/0.2)

  Scenario: Zombie moves randomly if not pursuing
    If not pursuing
      Then Zombie moves in random direction

  Scenario: Zombie attacks player in melee if adjacent
    If distance <= 1
      If cooldown > 0
        Then cooldown -= 1, no attack
      Else
        If player.sleeping==True
          Then player.health -= 7
        Else
          Then player.health -= 2
        cooldown is set to 5

  Scenario: Zombie cannot attack if on cooldown
    If cooldown>0, no attack

  Scenario: Attack wakes player from sleep
    If player is sleeping and health is reduced
      Then player.sleeping = False (handled in player logic)
```

**Code attribution:**  
- `Zombie.update()`, attack logic, cooldown mechanics


---

### 3. Skeleton

**Relevant code:**  
- `crafter/objects.py` — class Skeleton, `update()`, `_shoot()`

#### BDD Scenarios

```gherkin
Feature: Skeleton AI

  Scenario: Skeleton is removed at zero health
    When Skeleton.health <= 0
      Then Skeleton is removed from the world

  Scenario: Skeleton flees if player is within 3 tiles
    If distance <= 3
      Skeleton attempts to move away (opposite of toward, 60% main axis)

  Scenario: Skeleton shoots an arrow if within 5 tiles and random.uniform()<0.5
    If distance <= 5 and random.uniform()<0.5
      Skeleton calls _shoot(toward(player))

  Scenario: _shoot throws arrow object if reload==0 and direction is nonzero and location is walkable
    If reload==0 and direction != (0,0) and is_free(pos, Arrow.walkable)
      Then Arrow object spawned in facing direction, reload set to 4

  Scenario: Skeleton cannot shoot while reloading
    If reload > 0, then _shoot does nothing

  Scenario: Skeleton moves toward player if distance <= 8 and random.uniform()<0.3
    When met, move toward player

  Scenario: Skeleton random move with random.uniform()<0.2 otherwise
```

**Code attribution:**  
- `Skeleton.update()`
- `_shoot()` logic for reload and arrow

---

### 4. Arrow

**Relevant code:**  
- `crafter/objects.py` — class Arrow, `update()`

#### BDD Scenarios

```gherkin
Feature: Arrow logic

  Scenario: Arrow moves each tick along its facing
    When update is called, arrow attempts to move to pos+facing

  Scenario: Arrow hits object and deals damage
    If next tile contains an object
      Arrow deals 2 damage to object.health
      Arrow is removed

  Scenario: Arrow hits non-walkable tile (non-[grass, path, sand, water, lava])
    If next tile is not walkable
      Then arrow is removed
      If tile in ['table', 'furnace']
        Set tile to 'path'

  Scenario: Arrow continues if next tile is walkable and empty
    Arrow moves to next tile

  Scenario: Arrow can fly over water and lava
    Arrow.walkable always includes water and lava
    Arrow can occupy those tiles
```

**Code attribution:**  
- `Arrow.update()`
- `Arrow.walkable` staticproperty

---

### 5. Plant

**Relevant code:**  
- `crafter/objects.py` — class Plant, `update()`, `ripe` property

#### BDD Scenarios

```gherkin
Feature: Plant object

  Scenario: Plant growth each update
    When Plant.update() is called
      grown += 1

  Scenario: Plant becomes ripe when grown > 300
    When grown > 300
      Then plant.ripe == True
      (used to trigger harvest)

  Scenario: Plant takes damage from adjacent mobs
    For each adjacent tile, if it contains a Cow, Zombie, or Skeleton
      Then Plant.health -= 1 (if any found)

  Scenario: Plant is removed when health <= 0
    When Plant.health <= 0
      Then it is removed from the world
```

**Code attribution:**  
- `Plant.update()`
- `Plant.ripe` property

---

### 6. Fence

**Relevant code:**  
- `crafter/objects.py` — class Fence, `update()`

#### BDD Scenarios

```gherkin
Feature: Fence behavior

  Scenario: Fence is inert object
    On creation or update, fence does nothing (no side effects)
```

---

**(continued in followup: V. System/Engine rules, including chunk balance, step processing, and mob spawn/despawn logic.)**


### 1. World Map/Chunking, Object/Material Manipulation

**Relevant code:**  
- `crafter/engine.py` — class `World`, chunking methods: `add`, `remove`, `move`, `chunk_key`, material/object maps, area bounds checking

#### BDD Scenarios

```gherkin
Feature: World representation and manipulation

  Scenario: World has defined area and chunk size
    When the world is created
      Then the size is as set by the constructor parameters (area=..., chunk_size=...)

  Scenario: Objects are placed, tracked, and removed correctly
    When add(obj) is called, obj.pos is set, added to object list, chunk map, obj_map at obj.pos is set to index
    When remove(obj) is called, obj is removed from object list and chunk, obj_map at pos is cleared, obj.removed set True

  Scenario: Moving objects within the world
    When move(obj, new_pos) is called, checks new_pos is free, updates obj.pos, updates chunk map and obj_map

  Scenario: Material set and get logic
    When __setitem__(pos, material) is called, material is set at that pos
    When __getitem__(pos) is called, returns (material, object at pos) or (None, None) if out-of-bounds

  Scenario: Checking for free position
    When is_free(target) is called in any Object, returns True only if no object at target and material is in walkable set

  Scenario: Chunks divide the world into sections for balancing entity spawning/despawning
    When chunk_key(pos) is called, returns section bounds enclosing pos given chunk_size
```

**Code attribution:**  
- `engine.py` — all World methods: add, remove, move, chunk_key, etc.  
- Used throughout object/entity logic, and most notably in chunk balancing (env.py).

---

### 2. Views (Local/Item/Semantic)

**Relevant code:**  
- `crafter/engine.py` — classes `LocalView`, `ItemView`, `SemanticView`

#### BDD Scenarios

```gherkin
Feature: Local, item, and semantic view construction

  Scenario: LocalView creates a centered grid around player
    When LocalView.__call__ is invoked, produces an integer-grid image centered on player.pos, 
      with textures based on tile materials or overlaid objects, and daylight/darkness effect

  Scenario: ItemView draws each nonzero inventory item in fixed slots with amount text overlays

  Scenario: SemanticView builds a grid where each location encodes either the base material id or, if present, the object type id

  Scenario: UncoverView/GlobalView do nothing or are no-ops
```

**Code attribution:**  
- `engine.py` — `LocalView.__call__`, `ItemView.__call__`, `SemanticView.__call__`

---

### 3. Time & Daylight

**Relevant code:**  
- `crafter/env.py` — `Env._update_time()`
- `engine.py` — daylight usage in rendering

#### BDD Scenarios

```gherkin
Feature: Time progress and daylight cycle

  Scenario: Daylight is updated each step according to a periodic function
    When _update_time() is called, daylight is set to
      daylight = 1 - abs(cos(pi * ((step/300) % 1 + 0.3))) ** 3

  Scenario: Rendering (LocalView) is affected by daylight
    When daylight < 0.5, LocalView applies more color reduction and darkness effect
```

**Code attribution:**  
- env.py: `_update_time()`
- engine.py: LocalView._light()

---

### 4. Mob/Entity Balancing (spawning & despawning in chunks)

**Relevant code:**  
- `crafter/env.py` — `Env._balance_chunk()`, `_balance_object()`
- Entity constructors and region masks from engine.py/world

#### BDD Scenarios

```gherkin
Feature: Chunk balancing for mob spawning/despawning

  Scenario: _balance_chunk is called every 10 steps on all chunks
    When step modulo 10 == 0, for each chunk, _balance_chunk(chunk, objs) is called

  Scenario Outline: For each entity type, spawns and despawns are controlled

    Examples:
    | Entity     | Chunk Mask Material | Min dist spawn | Min dist despawn | Spawn probability | Despawn probability | Target num formula                | Construction Args                        |
    | Zombie     | grass              | 6              | 0                | 0.3 if night else 0.4 | 0.4         | 0 (space < 50) else 3.5-3*light   | (world, pos, player)                     |
    | Skeleton   | path               | 7              | 7                | 0.1                    | 0.1         | 0 (space < 6) else 1, 2           | (world, pos, player)                     |
    | Cow        | grass              | 5              | 5                | 0.01                   | 0.1         | 0 (space < 30) else 1, 1.5+light  | (world, pos)                             |

  Scenario: Spawning occurs only on empty positions at requisite distances
    If [creature count in chunk] < target_min and random.uniform()<spawn_prob
      Then attempt spawn: choose location uniformly in masked region of chunk,
        only if pos is empty and distance from player >= min_dist

  Scenario: Despawning occurs if count > target_max and random.uniform()<despawn_prob
    Then choose a random instance, only allowed if player distance >= min despawn dist
      -- if so, remove from world

  Scenario: All balancing is probabilistic and frequency modulated by chunk size and time of day (for zombies)
```

**Code attribution:**  
- env.py: `_balance_chunk()`, `_balance_object()`
- spawn math/statistics and checks

---

### 5. Step Processing & Tick Order

**Relevant code:**  
- `crafter/env.py` — `Env.step()`, per-tick update for every object

#### BDD Scenarios

```gherkin
Feature: Environment stepping and entity tick order

  Scenario: On each step, player and all nearby objects are updated
    When Env.step(action) is called:
      - player.action set per action index
      - For each object in world.objects, if distance < 2*max(view), obj.update() is called

  Scenario: Every 10 steps, balancing and spawn/despawn occurs as described above

  Scenario: Episode ends if health<=0 or step>=length

  Scenario: Each Env.step returns observation, reward, done, info dict
    Observations are the output image (rendered via LocalView/ItemView)
    Info dict contains: inventory, achievements, discount, semantic view, player position, reward
```

**Code attribution:**  
- env.py: Env.step()

---

### 6. Rendering & Observation Construction

**Relevant code:**  
- `crafter/env.py` — `Env.render()`, `_obs()`
- `engine.py` — LocalView, ItemView, etc.

#### BDD Scenarios

```gherkin
Feature: Rendering and observation construction

  Scenario: Observation is a 3-channel image of specified size
    When Env.render(size) is called, returns a (size[0], size[1], 3) array

  Scenario: LocalView and ItemView outputs are concatenated horizontally, centered in the full image size

  Scenario: SemanticView returns a matrix with ids for either background material or object type

  Scenario: Info dict returned by step includes semantic state in addition to rendered obs
```

**Code attribution:**  
- env.py: Env.render(), _obs(), Info dict
- engine.py: all view classes

---

## VI. BDD-Unsuitable / Technical "Rules"

**Not suitable for BDD (supporting infrastructure only):**
- Texture interpolation, loading, and image manipulation (engine.py: Textures, _draw, _draw_alpha)
- Data serialization and recording (recorder.py: StatsRecorder, VideoRecorder, EpisodeRecorder, EpisodeName)
- Gym interface wiring and compatibility (crafter/__init__.py)
- Plotting/analysis (analysis/*, examples/*)

---

## Statistical Note

**All random events** (e.g. spawning, collection probability for sapling, mob despawn) are determined with `random.uniform()` compared to thresholds. This means observed results are stochastic across repeated runs.

---

This completes an exhaustive BDD and rule mapping for the Crafter environment as specified:
- Every mechanic, stat, spawn, edge case, and achievement is covered.
- Every BDD is attributed to a file/class/function or data.yaml source.
- System and engine rules are BDD-ified where possible, with technical infrastructure annotated separately.
- All randomness/statistical spawn rules are expressed as BDDs.
