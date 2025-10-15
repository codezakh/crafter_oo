import pathlib
from typing import Literal, TypedDict, TypeAlias

# import ruamel.yaml

root = pathlib.Path(__file__).parent
# yaml = ruamel.yaml.YAML(typ="safe", pure=True)
# for key, value in yaml.load((root / "data.yaml").read_text()).items():
#     globals()[key] = value

ActionT: TypeAlias = Literal[
    "noop",
    "move_left",
    "move_right",
    "move_up",
    "move_down",
    "do",
    "sleep",
    "place_stone",
    "place_table",
    "place_furnace",
    "place_plant",
    "make_wood_pickaxe",
    "make_stone_pickaxe",
    "make_iron_pickaxe",
    "make_wood_sword",
    "make_stone_sword",
    "make_iron_sword",
]


actions: list[ActionT] = [
    "noop",
    "move_left",
    "move_right",
    "move_up",
    "move_down",
    "do",
    "sleep",
    "place_stone",
    "place_table",
    "place_furnace",
    "place_plant",
    "make_wood_pickaxe",
    "make_stone_pickaxe",
    "make_iron_pickaxe",
    "make_wood_sword",
    "make_stone_sword",
    "make_iron_sword",
]

MaterialT: TypeAlias = Literal[
    "water",
    "grass",
    "stone",
    "path",
    "sand",
    "tree",
    "lava",
    "coal",
    "iron",
    "diamond",
    "table",
    "furnace",
]

materials: list[MaterialT] = [
    "water",
    "grass",
    "stone",
    "path",
    "sand",
    "tree",
    "lava",
    "coal",
    "iron",
    "diamond",
    "table",
    "furnace",
]

CollectableT: TypeAlias = Literal[
    "wood",
    "stone",
    "coal",
    "iron",
    "diamond",
    "drink",
    "sapling",
    "tree",
    "water",
    "grass",
]

CraftingStationT: TypeAlias = Literal["table", "furnace"]

CraftableT: TypeAlias = Literal[
    "wood_pickaxe",
    "stone_pickaxe",
    "iron_pickaxe",
    "wood_sword",
    "stone_sword",
    "iron_sword",
]

PlaceableT: TypeAlias = Literal["stone", "table", "furnace", "plant"]


walkable: list[MaterialT] = ["grass", "path", "sand"]


class CraftingRecipe(TypedDict):
    uses: dict[CollectableT, int]
    nearby: list[CraftingStationT]
    gives: int


class CollectRecipe(TypedDict):
    require: dict[CraftableT, int]
    receive: dict[CollectableT, int]
    leaves: MaterialT
    probability: float


class PlaceRecipe(TypedDict):
    uses: dict[CollectableT | CraftableT, int]
    where: list[MaterialT]
    type: Literal["material", "object"]


class Item(TypedDict):
    max: int
    initial: int


ItemT: TypeAlias = Literal[
    "health",
    "food",
    "drink",
    "energy",
    "sapling",
    "wood",
    "stone",
    "coal",
    "iron",
    "diamond",
    "wood_pickaxe",
    "stone_pickaxe",
    "iron_pickaxe",
    "wood_sword",
    "stone_sword",
    "iron_sword",
]


items: dict[ItemT, Item] = {
    "health": Item(max=9, initial=9),
    "food": Item(max=9, initial=9),
    "drink": Item(max=9, initial=9),
    "energy": Item(max=9, initial=9),
    "sapling": Item(max=9, initial=0),
    "wood": Item(max=9, initial=0),
    "stone": Item(max=9, initial=0),
    "coal": Item(max=9, initial=0),
    "iron": Item(max=9, initial=0),
    "diamond": Item(max=9, initial=0),
    "wood_pickaxe": Item(max=9, initial=0),
    "stone_pickaxe": Item(max=9, initial=0),
    "iron_pickaxe": Item(max=9, initial=0),
    "wood_sword": Item(max=9, initial=0),
    "stone_sword": Item(max=9, initial=0),
    "iron_sword": Item(max=9, initial=0),
}


collect: dict[CollectableT, CollectRecipe] = {
    "tree": CollectRecipe(
        require={},
        receive={"wood": 1},
        leaves="grass",
        probability=1.0,
    ),
    "stone": CollectRecipe(
        require={"wood_pickaxe": 1},
        receive={"stone": 1},
        leaves="path",
        probability=1.0,
    ),
    "coal": CollectRecipe(
        require={"wood_pickaxe": 1},
        receive={"coal": 1},
        leaves="path",
        probability=1.0,
    ),
    "iron": CollectRecipe(
        require={"stone_pickaxe": 1},
        receive={"iron": 1},
        leaves="path",
        probability=1.0,
    ),
    "diamond": CollectRecipe(
        require={"iron_pickaxe": 1},
        receive={"diamond": 1},
        leaves="path",
        probability=1.0,
    ),
    "water": CollectRecipe(
        require={},
        receive={"drink": 1},
        leaves="water",
        probability=1.0,
    ),
    "grass": CollectRecipe(
        require={},
        receive={"sapling": 1},
        leaves="grass",
        probability=0.1,
    ),
}


place: dict[PlaceableT, PlaceRecipe] = {
    "stone": PlaceRecipe(
        uses={"stone": 1},
        where=["grass", "sand", "path", "water", "lava"],
        type="material",
    ),
    "table": PlaceRecipe(
        uses={"wood": 2},
        where=["grass", "sand", "path"],
        type="material",
    ),
    "furnace": PlaceRecipe(
        uses={"stone": 4},
        where=["grass", "sand", "path"],
        type="material",
    ),
    "plant": PlaceRecipe(
        uses={"sapling": 1},
        where=["grass"],
        type="object",
    ),
}

make: dict[CraftableT, CraftingRecipe] = {
    "wood_pickaxe": CraftingRecipe(
        uses={"wood": 1},
        nearby=["table"],
        gives=1,
    ),
    "stone_pickaxe": CraftingRecipe(
        uses={"wood": 1, "stone": 1},
        nearby=["table"],
        gives=1,
    ),
    "iron_pickaxe": CraftingRecipe(
        uses={"wood": 1, "coal": 1, "iron": 1},
        nearby=["table", "furnace"],
        gives=1,
    ),
    "wood_sword": CraftingRecipe(
        uses={"wood": 1},
        nearby=["table"],
        gives=1,
    ),
    "stone_sword": CraftingRecipe(
        uses={"wood": 1, "stone": 1},
        nearby=["table"],
        gives=1,
    ),
    "iron_sword": CraftingRecipe(
        uses={"wood": 1, "coal": 1, "iron": 1},
        nearby=["table", "furnace"],
        gives=1,
    ),
}

AchievementT: TypeAlias = Literal[
    "collect_coal",
    "collect_diamond",
    "collect_drink",
    "collect_iron",
    "collect_sapling",
    "collect_stone",
    "collect_wood",
    "defeat_skeleton",
    "defeat_zombie",
    "eat_cow",
    "eat_plant",
    "make_iron_pickaxe",
    "make_iron_sword",
    "make_stone_pickaxe",
    "make_stone_sword",
    "make_wood_pickaxe",
    "make_wood_sword",
    "place_furnace",
    "place_plant",
    "place_stone",
    "place_table",
    "wake_up",
]

achievements: list[AchievementT] = [
    "collect_coal",
    "collect_diamond",
    "collect_drink",
    "collect_iron",
    "collect_sapling",
    "collect_stone",
    "collect_wood",
    "defeat_skeleton",
    "defeat_zombie",
    "eat_cow",
    "eat_plant",
    "make_iron_pickaxe",
    "make_iron_sword",
    "make_stone_pickaxe",
    "make_stone_sword",
    "make_wood_pickaxe",
    "make_wood_sword",
    "place_furnace",
    "place_plant",
    "place_stone",
    "place_table",
    "wake_up",
]
