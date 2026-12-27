// Keep the entire search, including the tree, off the UI thread.
async function start() {
  importScripts("./pyodide.js");
  const py = await loadPyodide();
  const modules = ["board", "heuristic", "minimax", "game", "tree_node", "tree_printer", "session"];
  await Promise.all(modules.map(async name => {
    const file = name + ".py";
    const response = await fetch(file);
    if (!response.ok) throw new Error("Missing module: " + file);
    py.FS.writeFile(file, await response.text());
  }));
  return py.runPython("from session import request\nrequest");
}

let ready;
self.onmessage = async ({data: {id, path, body}}) => {
  try {
    ready ??= start();
    const request = await ready;
    const result = JSON.parse(request(path, JSON.stringify(body)));
    self.postMessage({id, ...result});
  } catch (error) {
    console.error(error);
    self.postMessage({id, error: "The AI failed to load or run. Check your connection and reload the page."});
  }
};
