"""
Лабораторна робота №6, завдання 3.2: дослідження впливу гіперпараметрів.

  1) alpha in {0.0001, 0.001, 0.005, 0.01, 0.05}, 2000 ітерацій -> точність + криві вартості;
  2) alpha = 0.005, ітерації {500, 1000, 2000, 3000, 5000} -> точність;
  3) час навчання Python/NumPy для базових параметрів (для порівняння з Java, завдання 3.4).

Вартість записується на КОЖНІЙ ітерації (а не раз на 100), щоб чесно виявити коливання/зростання.
Для дослідження кількості ітерацій модель навчається один раз на 5000 ітерацій, а параметри
знімаються на 500/1000/2000/3000/5000 ітерацій. Це тотожно окремим запускам: ініціалізація
нульова, алгоритм детермінований, тож перші N кроків будь-якого запуску однакові.

Запуск:
    python experiments.py
Результати: results/hp_learning_rates.png, results/hp_iterations.png, results/experiments.json
"""

import json
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from logistic_regression import (RESULTS_DIR, accuracy, flatten, initialize_with_zeros, load_dataset,
                                 model, predict, propagate, standardize)

LEARNING_RATES = (0.0001, 0.001, 0.005, 0.01, 0.05)
ITERATIONS = (500, 1000, 2000, 3000, 5000)
BASE_LR, BASE_ITERS = 0.005, 2000


def train_full_history(X, Y, num_iterations, learning_rate, snapshots=()):
    """Градієнтний спуск (ф. 15) з вартістю на кожній ітерації та знімками параметрів."""
    w, b = initialize_with_zeros(X.shape[0])
    costs, snaps = [], {}
    for i in range(num_iterations):
        grads, cost = propagate(w, b, X, Y)
        costs.append(float(cost))
        w = w - learning_rate * grads["dw"]
        b = b - learning_rate * grads["db"]
        if i + 1 in snapshots:
            snaps[i + 1] = (w.copy(), float(b))
    return w, b, np.array(costs), snaps


def cost_behaviour(costs):
    diffs = np.diff(costs)
    rises = int(np.sum(diffs > 0))
    return {
        "cost_first": float(costs[0]),
        "cost_last": float(costs[-1]),
        "cost_min": float(costs.min()),
        "cost_max": float(costs.max()),
        "num_rises": rises,                       # скільки разів J(i+1) > J(i)
        "first_rise_iter": int(np.argmax(diffs > 0)) + 1 if rises else None,
        "max_rise": float(diffs.max()) if rises else 0.0,
        "monotonic": rises == 0,
    }


def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    train_x_orig, train_y, test_x_orig, test_y, _ = load_dataset()
    train_x = standardize(flatten(train_x_orig))
    test_x = standardize(flatten(test_x_orig))
    report = {"learning_rates": [], "iterations": [], "timing": {}}

    # ---- 1. learning rate --------------------------------------------------------------------
    print("=" * 78 + "\n1. Вплив швидкості навчання (2000 ітерацій)\n" + "=" * 78)
    print(f"{'alpha':>8} {'train %':>9} {'test %':>8} {'J(0)':>9} {'J(1999)':>9} {'J min':>9} "
          f"{'J max':>9} {'зростань':>9}")
    curves = {}
    for lr in LEARNING_RATES:
        w, b, costs, _ = train_full_history(train_x, train_y, BASE_ITERS, lr)
        tr = accuracy(predict(w, b, train_x), train_y)
        te = accuracy(predict(w, b, test_x), test_y)
        beh = cost_behaviour(costs)
        curves[lr] = costs
        report["learning_rates"].append({"lr": lr, "train_acc": tr, "test_acc": te,
                                         "costs_every_100": costs[::100].tolist(), **beh})
        print(f"{lr:>8} {tr:>9.2f} {te:>8.2f} {beh['cost_first']:>9.6f} {beh['cost_last']:>9.6f} "
              f"{beh['cost_min']:>9.6f} {beh['cost_max']:>9.6f} {beh['num_rises']:>9}")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    for lr in LEARNING_RATES:
        axes[0].plot(curves[lr], label=f"α = {lr}", lw=1.2)
        axes[1].plot(curves[lr], label=f"α = {lr}", lw=1.2)
    axes[0].set_title("Вартість J від ітерації (повний масштаб)")
    axes[1].set_title("Те саме, логарифмічна шкала J")
    axes[1].set_yscale("log")
    for ax in axes:
        ax.set_xlabel("ітерація")
        ax.set_ylabel("J")
        ax.grid(alpha=0.3)
        ax.legend()
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / "hp_learning_rates.png", dpi=150, bbox_inches="tight")
    plt.close()

    # Збільшений фрагмент для α=0.05 та 0.01 — видно коливання
    plt.figure(figsize=(7, 4.2))
    for lr in (0.005, 0.01, 0.05):
        plt.plot(range(0, 300), curves[lr][:300], label=f"α = {lr}", lw=1.2)
    plt.xlabel("ітерація")
    plt.ylabel("J")
    plt.title("Перші 300 ітерацій: коливання вартості при великих α")
    plt.grid(alpha=0.3)
    plt.legend()
    plt.savefig(RESULTS_DIR / "hp_oscillations.png", dpi=150, bbox_inches="tight")
    plt.close()

    # ---- 2. кількість ітерацій ---------------------------------------------------------------
    print("\n" + "=" * 78 + f"\n2. Вплив кількості ітерацій (alpha = {BASE_LR})\n" + "=" * 78)
    _, _, costs, snaps = train_full_history(train_x, train_y, max(ITERATIONS), BASE_LR, set(ITERATIONS))
    print(f"{'ітерацій':>9} {'J(N-1)':>10} {'train %':>9} {'test %':>8} {'різниця':>9}")
    for n in ITERATIONS:
        w, b = snaps[n]
        tr = accuracy(predict(w, b, train_x), train_y)
        te = accuracy(predict(w, b, test_x), test_y)
        report["iterations"].append({"iters": n, "cost_last": float(costs[n - 1]),
                                     "train_acc": tr, "test_acc": te, "gap": tr - te})
        print(f"{n:>9} {costs[n - 1]:>10.6f} {tr:>9.2f} {te:>8.2f} {tr - te:>9.2f}")

    its = [r["iters"] for r in report["iterations"]]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(its, [r["train_acc"] for r in report["iterations"]], "o-", label="train accuracy")
    ax.plot(its, [r["test_acc"] for r in report["iterations"]], "s-", label="test accuracy")
    for r in report["iterations"]:
        ax.annotate(f"{r['test_acc']:.0f}", (r["iters"], r["test_acc"]), textcoords="offset points",
                    xytext=(0, -14), ha="center", fontsize=8)
    ax.set_xlabel("кількість ітерацій")
    ax.set_ylabel("точність, %")
    ax.set_title(f"Точність від кількості ітерацій (α = {BASE_LR})")
    ax.grid(alpha=0.3)
    ax.legend()
    plt.savefig(RESULTS_DIR / "hp_iterations.png", dpi=150, bbox_inches="tight")
    plt.close()

    # ---- 3. час навчання Python/NumPy (для завдання 3.4) -------------------------------------
    print("\n" + "=" * 78 + "\n3. Час навчання Python/NumPy (alpha = 0.005, 2000 ітерацій)\n" + "=" * 78)
    times = []
    for _ in range(3):
        t0 = time.perf_counter()
        d = model(train_x, train_y, test_x, test_y, num_iterations=BASE_ITERS, learning_rate=BASE_LR)
        times.append(time.perf_counter() - t0)
    report["timing"] = {"python_numpy_runs_s": times, "python_numpy_best_s": min(times),
                        "train_acc": d["train_accuracy"], "test_acc": d["test_accuracy"],
                        "numpy_version": np.__version__}
    print("Запуски, с: " + ", ".join(f"{t:.3f}" for t in times) + f"  (найкращий {min(times):.3f} с)")

    with open(RESULTS_DIR / "experiments.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\nРезультати збережено в: {RESULTS_DIR}")


if __name__ == "__main__":
    main()
