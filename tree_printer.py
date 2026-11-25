"""
tree_printer.py
---------------
Formats and prints the Minimax + Alpha-Beta search tree built by MinimaxAgent.
Clearly displays node types (MAX/MIN), move columns, backed-up minimax values,
alpha/beta bounds, heuristic evaluations at leaves, and pruned branches.
"""

from __future__ import annotations

import math
import sys
from typing import Optional

from tree_node import TreeNode


def _fmt_num(val: Optional[float]) -> str:
    """Format a minimax/alpha/beta/heuristic value cleanly."""
    if val is None:
        return "None"
    if math.isinf(val):
        return "+inf" if val > 0 else "-inf"
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return f"{val:.2f}" if isinstance(val, float) else str(val)


def _format_node_label(
    node: TreeNode,
    best_col: Optional[int] = None,
) -> str:
    """Build a single-line summary string for a TreeNode."""
    role = "MAX" if node.is_max else "MIN"
    move_str = "ROOT" if node.move_col is None else f"col={node.move_col}"

    parts = [f"[{role}] {move_str}"]

    # Explicitly tag leaves and show their board heuristic evaluation
    if node.heuristic_val is not None:
        parts.append(f"LEAF h={_fmt_num(node.heuristic_val)}")

    parts.append(f"val={_fmt_num(node.value)}")
    parts.append(f"alpha={_fmt_num(node.alpha)}, beta={_fmt_num(node.beta)}")

    label = " | ".join(parts)

    # Highlight the winning top-level AI move for fast tracing
    if node.depth == 1 and best_col is not None and node.move_col == best_col:
        label += "  <-- CHOSEN"

    return label


def format_tree(
    root: TreeNode,
    best_col: Optional[int] = None,
    max_print_depth: Optional[int] = None,
    ascii_only: bool = False,
) -> str:
    """Return a multi-line, indented string representation of the search tree.

    Args:
        root: Root TreeNode returned by MinimaxAgent.choose_move().
        best_col: Optional chosen column to tag at depth 1.
        max_print_depth: Optional depth cap for previewing huge trees
            (None prints the full explored tree).
        ascii_only: Use pure ASCII connectors ('|--', '`--') instead of
            Unicode box-drawing characters ('├──', '└──').
    """
    branch_mid = "|-- " if ascii_only else "├── "
    branch_end = "`-- " if ascii_only else "└── "
    pipe_cont = "|   " if ascii_only else "│   "
    empty_cont = "    "

    lines: list[str] = [_format_node_label(root, best_col=best_col)]

    def _walk(node: TreeNode, prefix: str) -> None:
        if max_print_depth is not None and node.depth >= max_print_depth:
            if node.children or node.pruned_children:
                lines.append(
                    f"{prefix}{branch_end}... "
                    f"({len(node.children)} child(ren) hidden beyond depth {max_print_depth})"
                )
            return

        has_pruned = bool(node.pruned_children)
        total_items = len(node.children) + (1 if has_pruned else 0)

        for idx, child in enumerate(node.children):
            is_last = idx == total_items - 1
            connector = branch_end if is_last else branch_mid
            lines.append(f"{prefix}{connector}{_format_node_label(child, best_col=best_col)}")

            child_prefix = prefix + (empty_cont if is_last else pipe_cont)
            _walk(child, child_prefix)

        if has_pruned:
            cutoff_type = "beta cutoff" if node.is_max else "alpha cutoff"
            pruned_str = (
                f"[PRUNED] cols={node.pruned_children} "
                f"({cutoff_type}: alpha={_fmt_num(node.alpha)} >= beta={_fmt_num(node.beta)})"
            )
            lines.append(f"{prefix}{branch_end}{pruned_str}")

    _walk(root, "")
    return "\n".join(lines)


def _supports_unicode_stdout() -> bool:
    """Check if the active stdout encoding can safely emit box-drawing chars."""
    encoding = getattr(sys.stdout, "encoding", None) or ""
    try:
        "├──└──│".encode(encoding)
        return True
    except (LookupError, UnicodeEncodeError):
        return False


def print_tree(
    root: TreeNode,
    best_col: Optional[int] = None,
    max_print_depth: Optional[int] = None,
    ascii_only: Optional[bool] = None,
) -> None:
    """Print the formatted Minimax + Alpha-Beta search tree to stdout."""
    use_ascii = (not _supports_unicode_stdout()) if ascii_only is None else ascii_only
    print(
        format_tree(
            root=root,
            best_col=best_col,
            max_print_depth=max_print_depth,
            ascii_only=use_ascii,
        )
    )


def save_tree_to_file(
    root: TreeNode,
    filepath: str,
    best_col: Optional[int] = None,
    header: Optional[str] = None,
    max_print_depth: Optional[int] = None,
) -> None:
    """Write the formatted tree to a UTF-8 text file (useful for report samples)."""
    tree_text = format_tree(
        root=root,
        best_col=best_col,
        max_print_depth=max_print_depth,
        ascii_only=False,
    )
    with open(filepath, "w", encoding="utf-8") as f:
        if header:
            f.write(header.rstrip() + "\n\n")
        f.write(tree_text + "\n")


def count_tree_stats(root: TreeNode) -> dict[str, int]:
    """Compute summary counts from an explored TreeNode tree."""
    total_nodes = 0
    leaf_nodes = 0
    pruned_branches = 0
    cutoff_events = 0

    stack = [root]
    while stack:
        curr = stack.pop()
        total_nodes += 1
        if curr.heuristic_val is not None:
            leaf_nodes += 1
        if curr.pruned_children:
            cutoff_events += 1
            pruned_branches += len(curr.pruned_children)
        stack.extend(curr.children)

    return {
        "total_nodes": total_nodes,
        "leaf_nodes": leaf_nodes,
        "cutoff_events": cutoff_events,
        "pruned_branches": pruned_branches,
    }