from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TreeNode:

    move_col: Optional[int]          # Column dropped to reach this node 
    depth: int
    is_max: bool                     # True = MAX (AI), False = MIN (Human)
    value: Optional[float] = None    # Final minimax value
    heuristic_val: Optional[float] = None  # Not none if evaluated leaves
    alpha: float = float("-inf")     # final alpha at this node
    beta: float = float("inf")       # final beta at this node
    pruned_children: list[int] = field(default_factory=list)  # columns skipped by pruning
    children: list[TreeNode] = field(default_factory=list)    # explored child nodes