import os, glob
import numpy as np
import matplotlib.pyplot as plt

RESULTS_DIR = "results"
configs = ["Fixed", "Limited", "ConstCredit", "LinearCredit", "Elastic"]
labels = {"Fixed":"Fixed service", "Limited":"Limited service",
          "ConstCredit":"Constant credit", "LinearCredit":"Linear credit",
          "Elastic":"Elastic service"}
markers = {"Fixed":"o", "Limited":"D", "ConstCredit":"^", "LinearCredit":"x", "Elastic":None}
linestyles = {"Fixed":"-", "Limited":"-", "ConstCredit":"-", "LinearCredit":"-", "Elastic":"--"}

data = {c: {} for c in configs}
sca_files = glob.glob(os.path.join(RESULTS_DIR, "*.sca"))

for fn in sca_files:
    configname = None
    load = None
    delays = []
    queues = []
    with open(fn) as f:
        for line in f:
            line = line.strip()
            if line.startswith("attr configname"):
                configname = line.split()[-1]
            elif line.startswith("itervar load"):
                load = float(line.split()[-1])
            elif line.startswith("scalar"):
                parts = line.split()
                if len(parts) >= 4:
                    module, name, value = parts[1], parts[2], parts[3]
                    if "onu[" in module:
                        try:
                            v = float(value)
                        except ValueError:
                            continue
                        if name == "meanDelay":
                            delays.append(v)
                        elif name == "avgQueueBytes":
                            queues.append(v)
    if configname is None or load is None or configname not in data:
        continue
    entry = data[configname].setdefault(load, {"delay": [], "queue": []})
    entry["delay"].extend(delays)
    entry["queue"].extend(queues)

plt.figure(figsize=(7,5))
for c in configs:
    loads = sorted(data[c].keys())
    means = [np.mean(data[c][l]["delay"]) if data[c][l]["delay"] else np.nan for l in loads]
    plt.semilogy(loads, means, marker=markers[c], linestyle=linestyles[c], label=labels[c])
plt.xlabel("Offered load")
plt.ylabel("Delay (s)")
plt.title("Mean packet delay")
plt.legend()
plt.grid(True, which="both")
plt.savefig("figure3_delay.png", dpi=150)

plt.figure(figsize=(7,5))
for c in configs:
    loads = sorted(data[c].keys())
    means = [np.mean(data[c][l]["queue"]) if data[c][l]["queue"] else np.nan for l in loads]
    plt.semilogy(loads, means, marker=markers[c], linestyle=linestyles[c], label=labels[c])
plt.xlabel("Offered load")
plt.ylabel("Bytes")
plt.title("Average queue size")
plt.legend()
plt.grid(True, which="both")
plt.savefig("figure4_queue.png", dpi=150)

plt.show()