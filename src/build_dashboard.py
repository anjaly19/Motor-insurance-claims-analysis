"""Embed the analysis results into the dashboard template -> dashboard/index.html."""
from pathlib import Path
t = Path("dashboard/template.html").read_text()
Path("dashboard/index.html").write_text(t.replace("__DATA__", Path("data/processed/results.json").read_text()))
print("Wrote dashboard/index.html")
