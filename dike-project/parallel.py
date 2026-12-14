"""Solves many areas at the same time and remembers the results. Nothing here is about dikes: it only saves time."""
import hashlib
import os
import pickle
from concurrent.futures import ProcessPoolExecutor
import pandas as pd

class Solver():
  """Never solves the same problem twice. The results are kept in a file, which is ignored as soon as the model or the data
  change.

  Inputs:
    function: solves one problem. Takes one job (tuple) and returns a dictionary of results
    sources: files of the model and of the data
    memory: file where the results are kept"""

  def __init__(self, function, sources, memory):
    code = hashlib.md5()
    for source in sources:
      with open(source, "rb") as f: code.update(f.read())
    self.version = code.hexdigest()
    self.function, self.memory = function, memory
    self.solved, self.workers = {}, None
    if os.path.exists(memory):
      with open(memory, "rb") as f: saved = pickle.load(f)
      if saved["version"] == self.version: self.solved = saved["solved"]

  def solve(self, jobs):
    """Table with one row per job."""
    new = [job for job in dict.fromkeys(jobs) if job not in self.solved]
    if new:
      if self.workers is None: self.workers = ProcessPoolExecutor(min(4, os.cpu_count() or 1))
      self.solved.update(zip(new, self.workers.map(self.function, new)))
      with open(self.memory + ".new", "wb") as f: pickle.dump({"version": self.version, "solved": self.solved}, f)
      os.replace(self.memory + ".new", self.memory)
    return pd.DataFrame([self.solved[job] for job in jobs]).set_index("area")
