from typing import Optional
from worlds.AutoWorld import World
from ..Helpers import clamp, get_items_with_value
from BaseClasses import MultiWorld, CollectionState
import re

def isCampaignEnabled(world: World, campaign_name: str) -> bool:
    opt = getattr(world.options, campaign_name, None)
    return bool(opt and opt.value)

# Checks if you got the Campaign - Done item, then compares it to your list of required goals.
def canVictory(world: World, state: CollectionState) -> bool:
    required_done_items = []

    if getattr(world.options, "Prophecies_Goal", None) and world.options.Prophecies_Goal.value:
        required_done_items.append("Prophecies Done")
    if getattr(world.options, "Factions_Goal", None) and world.options.Factions_Goal.value:
        required_done_items.append("Factions Done")
    if getattr(world.options, "Nightfall_Goal", None) and world.options.Nightfall_Goal.value:
        required_done_items.append("Nightfall Done")
    if getattr(world.options, "Eye_of_the_North_Goal", None) and world.options.Eye_of_the_North_Goal.value:
        required_done_items.append("Eye of the North Done")

    # All toggled-on campaign goals must be completed
    return all(state.has(item, world.player) for item in required_done_items)

# for Proph: Enough Story items to clear Gates of Kryta. Factions: Kaineng City, and Nightfall: Consulate Docks.
def _hasReachedMissionBoat(world: World, state: CollectionState) -> bool:
    p = world.player
    if state.has("Prophecies - Start", p):
        return state.has("Progressive Prophecies Story", p, 6)
    if state.has("Factions - Start", p):
        return state.has("Progressive Factions Story", p, 2)
    if state.has("Nightfall - Start", p):
        return state.has("Progressive Nightfall Story", p, 3)
    return False

# Needs Lion's Arch, Kaineng City or Consulate Docks, plus the optional Travel Pass
def canAccessCampaign(world: World, state: CollectionState, target_campaign: str) -> bool:
    p = world.player
    normalized = target_campaign.replace("_", " ")

    if state.has(f"{normalized} - Start", p):
        return True

    if normalized == "Eye of the North":
        return canAccessEotN(world, state)

    if not _hasReachedMissionBoat(world, state):
        return False

    if world.options.Require_Travel_Passes.value:
        return state.has(f"Travel Pass - {normalized}", p)

    return True

# needs level 10 and the travel pass (if toggled). Technically also needs access to Lion's Arch / Kaineng City, but eh.
def canAccessEotN(world: World, state: CollectionState) -> bool:
    p = world.player

    if not canReachLevel(world, state, 10):
        return False

    if not _hasReachedMissionBoat(world, state):
        return False

    if world.options.Require_Travel_Passes.value:
        return state.has("Travel Pass - Eye of the North", p)
        
    return True

# Levels in logic are determined by number of Progressive Story items found, to at least offer some gating.
def canReachLevel(world: World, state: CollectionState, level: int) -> bool:
    p = world.player

    # Level 5 always starts in logic
    if level <= 5:
        return True

    if state.has("Prophecies - Start", p):
        story_item = "Progressive Prophecies Story"
        # Prophecies is a slower burn, though Reforged helps
        thresholds = {
            6:2, 7:2, 8:2,
            9:3, 10:3, 
            11:4, 12:6, 13:6,
            14:7,
            15:9, 16:9, 17:9,
            18:14, 19:14, 20:14,
        }
    elif state.has("Factions - Start", p):
        story_item = "Progressive Factions Story"
        # Factions is super fast
        thresholds = {
            6:1, 7:1, 8:1, 9:1, 10:1,
            11:2, 12:2, 13:2, 14:2, 15:2,
            16:3, 17:3, 18:3, 19:3, 20:3,
        }
    else:
        story_item = "Progressive Nightfall Story"
        # Nightfall has a nice in-between pacing
        thresholds = {
            6:2, 7:2, 8:2, 9:2, 
            10:3, 11:3, 12:3,
            13:4, 14:4, 15:4, 16:4,
            17:5, 18:5, 19:5, 20:5
        }

    needed = thresholds.get(level, 0)
    return needed <= 0 or state.has(story_item, p, needed)
