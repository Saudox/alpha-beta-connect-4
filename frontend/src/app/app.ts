import { DecimalPipe } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, ElementRef, inject, ViewChild } from '@angular/core';

type Player = 'human' | 'ai';
type Cell = Player | null;
type Bound = number | string | null;

interface Candidate {
  col: number;
  score: number;
  pruned: number;
  examined: number;
}

interface Decision {
  bestCol: number;
  score: number;
  nodes: number;
  leaves: number;
  pruned: number;
  cutoffs: number;
  seconds: number;
  candidates: Candidate[];
}

interface SearchNode {
  id: string;
  moveCol: number | null;
  depth: number;
  isMax: boolean;
  value: Bound;
  heuristic: Bound;
  alpha: Bound;
  beta: Bound;
  prunedColumns: number[];
  children: SearchNode[];
}

interface TreeItem {
  id: string;
  node: SearchNode | null;
  parent: SearchNode | null;
  prunedColumns: number[];
  x: number;
  y: number;
}

interface TreeEdge {
  key: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  pruned: boolean;
  best: boolean;
}

interface GameState {
  id: string;
  board: Cell[][];
  pieces: number;
  scores: { human: number; ai: number };
  heuristic: number;
  turn: Player | 'over';
  winner: Player | 'draw' | null;
  humanColor: 'red' | 'yellow';
  aiColor: 'red' | 'yellow';
  depth: number;
  lastMove: { row: number; col: number; player: Player } | null;
  decision: Decision | null;
}

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [DecimalPipe],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class AppComponent {
  private readonly http = inject(HttpClient);
  private loadedTreeKey = '';
  private requestedTreeKey = '';
  @ViewChild('treeScroller') private treeScroller?: ElementRef<HTMLDivElement>;

  state: GameState | null = null;
  depth = 3;
  depthInput = '3';
  humanColor: 'red' | 'yellow' = 'red';
  firstPlayer: 'human' | 'ai' = 'human';
  busy = false;
  pending: { row: number; col: number } | null = null;

  showLines = false;
  lines: { x1: number; x2: number; y1: number; y2: number }[] = [];

  ngOnInit(): void {
    this.startGame();
  }

  error = '';
  treeError = '';
  treeLoading = false;
  tree: SearchNode | null = null;
  selectedTreeId = '';
  expandedTreeIds = new Set<string>();
  treeItems: TreeItem[] = [];
  treeEdges: TreeEdge[] = [];
  treeWidth = 680;
  treeHeight = 200;
  treeZoom = 1;
  bestPathIds = new Set<string>();

  get humanDisc(): string {
    const color = this.state?.humanColor ?? this.humanColor;
    return color === 'yellow' ? '#ffd45c' : '#ff6378';
  }

  get aiDisc(): string {
    const color = this.state?.aiColor ?? (this.humanColor === 'red' ? 'yellow' : 'red');
    return color === 'red' ? '#ff6378' : '#ffd45c';
  }

  get turnLabel(): string {
    if (!this.state) return this.busy ? 'Loading the game…' : 'Start a game';
    if (this.state.turn === 'over') return 'Game complete';
    if (this.busy) return 'AI is thinking…';
    return this.state.turn === 'human' ? 'Your turn' : 'AI to move';
  }

  get treeKey(): string {
    return this.state ? `${this.state.id}:${this.state.pieces}` : '';
  }

  get selectedTreeItem(): TreeItem | null {
    return this.treeItems.find((item) => item.id === this.selectedTreeId) ?? null;
  }

  startGame(): void {
    if (this.busy) return;
    this.error = '';
    const requestedDepth = Number(this.depthInput);
    if (!Number.isInteger(requestedDepth) || requestedDepth < 1 || requestedDepth > 6) {
      this.error = 'Search depth K must be a whole number from 1 to 6.';
      return;
    }
    this.depth = requestedDepth;
    this.busy = true;
    this.resetTree();
    this.http.post<GameState>('/api/games', {
      depth: this.depth,
      humanColor: this.humanColor,
      firstPlayer: this.firstPlayer,
    }).subscribe({
      next: (state) => this.acceptState(state),
      error: (err: { error?: { error?: string } }) => {
        this.error = err.error?.error ?? 'Could not start the game. Is Flask running?';
        this.busy = false;
      },
    });
  }

  drop(col: number): void {
    if (!this.state || this.busy || this.state.turn !== 'human') return;
    if (this.state.board[0][col] !== null) return;
    this.busy = true;
    this.error = '';
    let row = 0;
    while (row < 5 && this.state.board[row + 1][col] === null) row++;
    this.pending = { row, col };
    const landed = performance.now();
    this.http.post<GameState>(`/api/games/${this.state.id}/moves`, { col }).subscribe({
      next: (state) => {
        // Let the human disc land before revealing even a very fast reply.
        const delay = state.lastMove?.player === 'ai' ? Math.max(0, 320 - (performance.now() - landed)) : 0;
        setTimeout(() => this.acceptState(state), delay);
      },
      error: (err: { error?: { error?: string } }) => {
        this.pending = null;
        this.error = err.error?.error ?? 'That move could not be played.';
        this.busy = false;
      },
    });
  }

  loadTree(): void {
    if (!this.state?.decision || !this.state) return;
    const key = this.treeKey;
    if (this.loadedTreeKey === key || this.requestedTreeKey === key) return;

    this.requestedTreeKey = key;
    this.treeLoading = true;
    this.treeError = '';
    this.http.get<{ tree: SearchNode | null }>(`/api/games/${this.state.id}/tree`).subscribe({
      next: ({ tree }) => {
        if (this.treeKey !== key) return;
        this.tree = tree;
        this.loadedTreeKey = key;
        this.requestedTreeKey = '';
        this.treeLoading = false;
        this.expandedTreeIds = new Set(tree ? [tree.id] : []);
        this.bestPathIds = tree ? this.findBestPath(tree) : new Set();
        this.selectedTreeId = tree?.id ?? '';
        this.layoutTree(true);
      },
      error: (err: { error?: { error?: string } }) => {
        if (this.treeKey !== key) return;
        this.treeError = err.error?.error ?? 'Could not load the search tree.';
        this.requestedTreeKey = '';
        this.treeLoading = false;
      },
    });
  }

  toggleTreeItem(item: TreeItem): void {
    this.selectedTreeId = item.id;
    if (item.node && (item.node.children.length > 0 || item.node.prunedColumns.length > 0)) {
      const expanded = new Set(this.expandedTreeIds);
      if (expanded.has(item.id)) expanded.delete(item.id);
      else expanded.add(item.id);
      this.expandedTreeIds = expanded;
      this.layoutTree();
    }
  }

  showBestLine(): void {
    if (!this.tree || !this.state?.decision) return;
    this.bestPathIds = this.findBestPath(this.tree);
    this.expandedTreeIds = new Set(this.bestPathIds);
    this.selectedTreeId = [...this.bestPathIds].at(-1) ?? this.tree.id;
    this.layoutTree();
  }

  collapseTree(): void {
    this.expandedTreeIds = new Set();
    this.bestPathIds = new Set();
    if (this.tree) this.selectedTreeId = this.tree.id;
    this.layoutTree(true);
  }

  zoomTreeIn(): void {
    this.setTreeZoom(Math.min(3, this.treeZoom * 1.2));
  }

  zoomTreeOut(): void {
    this.setTreeZoom(Math.max(0.15, this.treeZoom / 1.2));
  }

  resetTreeZoom(): void {
    this.setTreeZoom(1);
  }

  showWholeTree(): void {
    if (!this.tree) return;
    const expanded = new Set<string>();
    this.addAllExpandableNodes(this.tree, expanded);
    this.expandedTreeIds = expanded;
    this.bestPathIds = this.findBestPath(this.tree);
    this.layoutTree(true);
  }

  scoreWidth(score: number): number {
    return Math.max(0, Math.min(100, ((score + 3000) / 6000) * 100));
  }

  candidateLabel(candidate: Candidate): string {
    return candidate.col === this.state?.decision?.bestCol ? 'Chosen' : 'Alternative';
  }

  itemRole(item: TreeItem): string {
    if (!item.node) return 'PRUNED';
    const move = item.node.moveCol === null ? 'ROOT' : `col ${item.node.moveCol}`;
    return `${item.node.isMax ? 'MAX' : 'MIN'} · ${move}`;
  }

  itemValue(item: TreeItem): string {
    if (!item.node) return `columns ${item.prunedColumns.join(', ')}`;
    if (item.node.heuristic !== null) return `LEAF h = ${this.formatBound(item.node.heuristic)}`;
    return `value = ${this.formatBound(item.node.value)}`;
  }

  itemBounds(item: TreeItem): string {
    if (!item.node) {
      const cutoff = item.parent?.isMax ? 'β cutoff' : 'α cutoff';
      return `${cutoff} · α ${this.formatBound(item.parent?.alpha ?? null)} ≥ β ${this.formatBound(item.parent?.beta ?? null)}`;
    }
    return `α ${this.formatBound(item.node.alpha)} · β ${this.formatBound(item.node.beta)}`;
  }

  itemBadge(item: TreeItem): string {
    if (!item.node) return '';
    if (this.expandedTreeIds.has(item.node.id)) return '−';
    return `+${item.node.children.length + (item.node.prunedColumns.length ? 1 : 0)}`;
  }

  itemHasChildren(item: TreeItem): boolean {
    return !!item.node && (item.node.children.length > 0 || item.node.prunedColumns.length > 0);
  }

  formatBound(value: Bound): string {
    if (value === null) return '—';
    if (typeof value === 'string') return value;
    return Number.isInteger(value) ? `${value}` : value.toFixed(2);
  }

  private acceptState(state: GameState): void {
    this.pending = null;
    if (this.state?.id !== state.id) this.showLines = false;
    this.state = state;
    this.lines = [];
    for (const [r, row] of state.board.entries()) {
      for (const [c, cell] of row.entries()) {
        if (!cell) continue;
        for (const [dr, dc] of [[0, 1], [1, 0], [1, 1], [1, -1]]) {
          if ([1, 2, 3].every(i => state.board[r + dr * i]?.[c + dc * i] === cell)) {
            this.lines.push({ x1: c, y1: r, x2: c + 3 * dc, y2: r + 3 * dr });
          }
        }
      }
    }
    this.busy = false;
    this.resetTree();
    if (state.decision && state.decision.nodes <= 1000) this.loadTree();
  }

  private resetTree(): void {
    this.tree = null;
    this.treeError = '';
    this.treeLoading = false;
    this.loadedTreeKey = '';
    this.requestedTreeKey = '';
    this.selectedTreeId = '';
    this.expandedTreeIds = new Set();
    this.treeItems = [];
    this.treeEdges = [];
    this.bestPathIds = new Set();
  }

  private addAllExpandableNodes(node: SearchNode, expanded: Set<string>): void {
    if (node.children.length || node.prunedColumns.length) expanded.add(node.id);
    for (const child of node.children) this.addAllExpandableNodes(child, expanded);
  }

  private findBestPath(root: SearchNode): Set<string> {
    const path = new Set<string>();
    let current: SearchNode = root;
    while (true) {
      const node = current;
      path.add(node.id);
      if (!node.children.length) break;
      const nextNode: SearchNode | undefined = node.depth === 0
        ? node.children.find((child) => child.moveCol === this.state?.decision?.bestCol)
        : node.children.find((child) => child.value === node.value);
      if (!nextNode) break;
      current = nextNode;
    }
    return path;
  }

  private setTreeZoom(value: number): void {
    this.treeZoom = Math.round(value * 100) / 100;
    requestAnimationFrame(() => {
      const scroller = this.treeScroller?.nativeElement;
      if (scroller) scroller.scrollLeft = Math.max(0, (this.treeWidth * this.treeZoom - scroller.clientWidth) / 2);
    });
  }

  private layoutTree(centerRoot = false): void {
    if (!this.tree) {
      this.treeItems = [];
      this.treeEdges = [];
      return;
    }

    const cardWidth = 184;
    const cardHeight = 76;
    const gapX = 208;
    const gapY = 142;
    const marginX = 112;
    const marginY = 66;
    const items: TreeItem[] = [];
    const edges: TreeEdge[] = [];
    let leafIndex = 0;
    let maxDepth = 0;

    const place = (node: SearchNode): TreeItem => {
      const children: Array<{ item: TreeItem; x: number }> = [];
      if (this.expandedTreeIds.has(node.id)) {
        for (const child of node.children) {
          const item = place(child);
          children.push({ item, x: item.x });
        }
        if (node.prunedColumns.length) {
          const item: TreeItem = {
            id: `${node.id}:pruned`, node: null, parent: node,
            prunedColumns: node.prunedColumns,
            x: marginX + leafIndex * gapX,
            y: marginY + (node.depth + 1) * gapY,
          };
          leafIndex += 1;
          maxDepth = Math.max(maxDepth, node.depth + 1);
          items.push(item);
          children.push({ item, x: item.x });
        }
      }

      let x: number;
      if (children.length) x = (children[0].x + children[children.length - 1].x) / 2;
      else {
        x = marginX + leafIndex * gapX;
        leafIndex += 1;
      }
      const item: TreeItem = {
        id: node.id, node, parent: null, prunedColumns: [],
        x, y: marginY + node.depth * gapY,
      };
      maxDepth = Math.max(maxDepth, node.depth);
      items.push(item);
      for (const child of children) {
        edges.push({
          key: `${node.id}->${child.item.id}`,
          x1: item.x, y1: item.y + cardHeight / 2,
          x2: child.item.x, y2: child.item.y - cardHeight / 2,
          pruned: child.item.node === null,
          best: this.bestPathIds.has(node.id) && this.bestPathIds.has(child.item.id),
        });
      }
      return item;
    };

    place(this.tree);
    this.treeItems = items;
    this.treeEdges = edges;
    this.treeWidth = Math.max(680, marginX * 2 + Math.max(1, leafIndex - 1) * gapX + cardWidth);
    this.treeHeight = marginY * 2 + maxDepth * gapY + cardHeight;
    if (centerRoot) {
      requestAnimationFrame(() => {
        const scroller = this.treeScroller?.nativeElement;
        if (scroller) scroller.scrollLeft = Math.max(0, (this.treeWidth * this.treeZoom - scroller.clientWidth) / 2);
      });
    }
  }
}
