# Connect Four with alpha-beta pruning

The first four in a row doesn't end the game. We play all 42 moves, then count how many lines of four each player made. That changes the search quite a bit. A move that scores now can leave room for two lines on the next turn.

![A 16-disc position with the move scores and pruned branches](docs/search.png)

## Play

Run `python main.py` for the terminal version. Pick a color, choose who starts and enter a search depth. Try depth 3 first. Columns are numbered 0 through 6.

For the browser version, use Python 3.10+ and Node.js 22.12+.

```sh
python -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
python webapp.py
```

Open [127.0.0.1:5000](http://127.0.0.1:5000). Flask serves the Angular build and keeps games in memory. To work on the interface, leave Flask running and run `npm start` in `frontend` for the development server on port 4200.

## Inspect the search

```sh
python benchmark.py --max-k 6
```

The benchmark replays three fixed positions and writes `benchmark_results.csv` plus two text trees for the middle position. Add `--no-samples` to skip the trees.

In the [sample run](examples/benchmark_results.csv), depth 6 expanded 26,064 nodes in the middle position and only 902 in the late one. By then, three of the seven columns were full.
