"""
Лабораторна робота №6
Логістична регресія з погляду нейронної мережі: розпізнавання котів на зображеннях.

Номери формул (ф. N) відповідають методичним вказівкам.

Запуск:
    python logistic_regression.py                       # повний цикл
    python logistic_regression.py --iters 3000 --lr 0.003
    python logistic_regression.py --my-images my_images # + власні зображення
    python logistic_regression.py --no-study            # без дослідження learning rate
    python logistic_regression.py --export              # експорт датасету в CSV
"""

import argparse
import copy
from pathlib import Path

import h5py
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "datasets"
RESULTS_DIR = BASE_DIR / "results"
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
EPS = 1e-15


# =============================================================================
# 1. Дані
# =============================================================================

def load_dataset(data_dir=DATA_DIR):
    with h5py.File(data_dir / "train_catvnoncat.h5", "r") as f:
        train_x_orig = np.array(f["train_set_x"][:])
        train_y = np.array(f["train_set_y"][:])
    with h5py.File(data_dir / "test_catvnoncat.h5", "r") as f:
        test_x_orig = np.array(f["test_set_x"][:])
        test_y = np.array(f["test_set_y"][:])
        classes = np.array(f["list_classes"][:])

    train_y = train_y.reshape((1, train_y.shape[0]))
    test_y = test_y.reshape((1, test_y.shape[0]))
    return train_x_orig, train_y, test_x_orig, test_y, classes


def flatten(x_orig):
    # (m, num_px, num_px, 3) -> (num_px*num_px*3, m)   (ф. 1)
    return x_orig.reshape(x_orig.shape[0], -1).T


def standardize(x_flat):
    # (ф. 2)
    return x_flat / 255.


def load_image(path, num_px):
    img = Image.open(path).convert("RGB").resize((num_px, num_px))
    return np.array(img)


def load_my_images(folder, num_px):
    """Зображення з folder/cat (y=1) та folder/non-cat (y=0)."""
    images, labels, names = [], [], []
    for label, sub in ((1, "cat"), (0, "non-cat")):
        d = Path(folder) / sub
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if p.suffix.lower() in IMAGE_EXT:
                images.append(load_image(p, num_px))
                labels.append(label)
                names.append(f"{sub}/{p.name}")
    if not images:
        return None, None, []
    return np.stack(images), np.array(labels).reshape(1, -1), names


def export_dataset(train_x_flatten, train_y, test_x_flatten, test_y, out_dir):
    """CSV для реалізації іншою мовою: рядок = одне зображення (12288 значень 0..255)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    np.savetxt(out_dir / "train_x.csv", train_x_flatten.T, fmt="%d", delimiter=",")
    np.savetxt(out_dir / "train_y.csv", train_y.T, fmt="%d")
    np.savetxt(out_dir / "test_x.csv", test_x_flatten.T, fmt="%d", delimiter=",")
    np.savetxt(out_dir / "test_y.csv", test_y.T, fmt="%d")
    print(f"Датасет експортовано в: {out_dir}")


# =============================================================================
# 2. Будівельні блоки моделі
# =============================================================================

def sigmoid(z):
    # (ф. 4)
    s = 1 / (1 + np.exp(-z))
    return s


def initialize_with_zeros(dim):
    w = np.zeros((dim, 1))
    b = 0.0
    return w, b


def propagate(w, b, X, Y):
    m = X.shape[1]

    # Пряме поширення (ф. 10, 11)
    A = sigmoid(np.dot(w.T, X) + b)
    A = np.clip(A, EPS, 1 - EPS)

    # Функція вартості (ф. 12)
    cost = -(np.dot(Y, np.log(A).T) + np.dot(1 - Y, np.log(1 - A).T)) / m

    # Зворотне поширення (ф. 13, 14)
    dw = np.dot(X, (A - Y).T) / m
    db = np.sum(A - Y) / m

    cost = np.squeeze(np.array(cost))
    grads = {"dw": dw, "db": db}
    return grads, cost


def optimize(w, b, X, Y, num_iterations=100, learning_rate=0.009, print_cost=False):
    w = copy.deepcopy(w)
    b = copy.deepcopy(b)
    costs = []

    for i in range(num_iterations):
        grads, cost = propagate(w, b, X, Y)
        dw = grads["dw"]
        db = grads["db"]

        # Градієнтний спуск (ф. 15)
        w = w - learning_rate * dw
        b = b - learning_rate * db

        if i % 100 == 0:
            costs.append(cost)
            if print_cost:
                print("Cost after iteration %i: %f" % (i, cost))

    params = {"w": w, "b": b}
    grads = {"dw": dw, "db": db}
    return params, grads, costs


def predict(w, b, X):
    w = w.reshape(X.shape[0], 1)
    A = sigmoid(np.dot(w.T, X) + b)
    # Поріг 0.5 (ф. 16)
    Y_prediction = (A > 0.5).astype(float)
    return Y_prediction


def accuracy(Y_pred, Y):
    # (ф. 17)
    return 100 - np.mean(np.abs(Y_pred - Y)) * 100


# =============================================================================
# 3. Модель
# =============================================================================

def model(X_train, Y_train, X_test, Y_test, num_iterations=2000, learning_rate=0.5, print_cost=False):
    w, b = initialize_with_zeros(X_train.shape[0])

    params, grads, costs = optimize(w, b, X_train, Y_train, num_iterations, learning_rate, print_cost)
    w = params["w"]
    b = params["b"]

    Y_prediction_test = predict(w, b, X_test)
    Y_prediction_train = predict(w, b, X_train)

    train_acc = accuracy(Y_prediction_train, Y_train)
    test_acc = accuracy(Y_prediction_test, Y_test)
    if print_cost:
        print("train accuracy: {} %".format(train_acc))
        print("test accuracy: {} %".format(test_acc))

    d = {"costs": costs,
         "Y_prediction_test": Y_prediction_test,
         "Y_prediction_train": Y_prediction_train,
         "w": w,
         "b": b,
         "learning_rate": learning_rate,
         "num_iterations": num_iterations,
         "train_accuracy": train_acc,
         "test_accuracy": test_acc}
    return d


# =============================================================================
# 4. Самоперевірка (еталонні значення з оригінального завдання)
# =============================================================================

def self_tests():
    assert np.allclose(sigmoid(np.array([0, 2])), [0.5, 0.88079708])

    w, b = initialize_with_zeros(2)
    assert w.shape == (2, 1) and np.all(w == 0)
    assert type(b) == float and b == 0.0

    w, b = np.array([[1.], [2.]]), 1.5
    X = np.array([[1., -2., -1.], [3., 0.5, -3.2]])
    Y = np.array([[1, 1, 0]])
    grads, cost = propagate(w, b, X, Y)
    assert grads["dw"].shape == (2, 1)
    assert np.allclose(grads["dw"], [[0.25071532], [-0.06604096]])
    assert np.isclose(grads["db"], -0.1250040450043965)
    assert np.isclose(cost, 0.15900537707692405)

    params, grads, costs = optimize(w, b, X, Y, num_iterations=100, learning_rate=0.009)
    assert np.allclose(params["w"], [[0.80956046], [2.0508202]])
    assert np.isclose(params["b"], 1.5948713189708588)
    assert np.allclose(grads["dw"], [[0.17860505], [-0.04840656]])
    assert np.isclose(grads["db"], -0.08888460336847771)
    assert len(costs) == 1 and np.isclose(costs[0], 0.15900538)

    w, b = np.array([[0.1124579], [0.23106775]]), -0.3
    X = np.array([[1., -1.1, -3.2], [1.2, 2., 0.1]])
    assert np.array_equal(predict(w, b, X), [[1., 1., 0.]])

    print("All tests passed!")


# =============================================================================
# 5. Візуалізація
# =============================================================================

def save_example(x_orig, y, classes, index, path):
    label = classes[int(np.squeeze(y[:, index]))].decode("utf-8")
    plt.figure(figsize=(3, 3))
    plt.imshow(x_orig[index])
    plt.title(f"index={index}, y={int(y[0, index])} ({label})")
    plt.axis("off")
    plt.savefig(path, bbox_inches="tight")
    plt.close()


def save_cost_curve(d, path):
    plt.figure()
    plt.plot(np.squeeze(d["costs"]))
    plt.ylabel("cost")
    plt.xlabel("iterations (per hundreds)")
    plt.title("Learning rate = " + str(d["learning_rate"]))
    plt.grid(alpha=0.3)
    plt.savefig(path, bbox_inches="tight")
    plt.close()


def save_image_grid(x_orig, y_true, y_pred, classes, titles, path, cols=5):
    n = x_orig.shape[0]
    if n == 0:
        return
    rows = int(np.ceil(n / cols))
    plt.figure(figsize=(2.2 * cols, 2.6 * rows))
    for i in range(n):
        ax = plt.subplot(rows, cols, i + 1)
        ax.imshow(x_orig[i])
        t, p = int(y_true[0, i]), int(y_pred[0, i])
        ax.set_title(f"{titles[i]}\ny={t}, pred={classes[p].decode()}",
                     fontsize=8, color="green" if t == p else "red")
        ax.axis("off")
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close()


# =============================================================================
# 6. Дослідження вибору learning rate
# =============================================================================

def learning_rate_study(train_x, train_y, test_x, test_y, path,
                        learning_rates=(0.01, 0.001, 0.0001), num_iterations=1500):
    models = {}
    for lr in learning_rates:
        print("Training a model with learning rate: " + str(lr))
        models[lr] = model(train_x, train_y, test_x, test_y,
                           num_iterations=num_iterations, learning_rate=lr, print_cost=False)
        print("train accuracy: {:.2f} %, test accuracy: {:.2f} %".format(
            models[lr]["train_accuracy"], models[lr]["test_accuracy"]))
        print("\n" + "-" * 55 + "\n")

    plt.figure()
    for lr in learning_rates:
        plt.plot(np.squeeze(models[lr]["costs"]), label=str(lr))
    plt.ylabel("cost")
    plt.xlabel("iterations (hundreds)")
    legend = plt.legend(loc="upper center", shadow=True)
    legend.get_frame().set_facecolor("0.90")
    plt.grid(alpha=0.3)
    plt.savefig(path, bbox_inches="tight")
    plt.close()
    return models


# =============================================================================
# 7. Власні зображення: прогноз і перенавчання
# =============================================================================

def my_images_experiment(folder, d, data, num_px, args):
    train_x_orig, train_y, test_x_orig, test_y, classes, train_x, test_x = data
    my_x_orig, my_y, names = load_my_images(folder, num_px)
    if my_x_orig is None:
        print(f"У каталозі '{folder}' немає зображень (очікуються підкаталоги cat/ та non-cat/).")
        return

    my_x = standardize(flatten(my_x_orig))
    print(f"Власних зображень: {my_x.shape[1]} (котів: {int(my_y.sum())})")

    pred_before = predict(d["w"], d["b"], my_x)
    print("Точність базової моделі на власних зображеннях: {:.2f} %".format(accuracy(pred_before, my_y)))
    save_image_grid(my_x_orig, my_y, pred_before, classes, names, RESULTS_DIR / "my_images_before.png")

    # Розширення навчальної вибірки та перенавчання
    train_x_ext = np.concatenate([train_x, my_x], axis=1)
    train_y_ext = np.concatenate([train_y, my_y], axis=1)
    print(f"Розширена навчальна вибірка: {train_x_ext.shape}")

    d_ext = model(train_x_ext, train_y_ext, test_x, test_y,
                  num_iterations=args.iters, learning_rate=args.lr, print_cost=True)
    pred_after = predict(d_ext["w"], d_ext["b"], my_x)
    print("Точність перенавченої моделі на власних зображеннях: {:.2f} %".format(accuracy(pred_after, my_y)))
    save_image_grid(my_x_orig, my_y, pred_after, classes, names, RESULTS_DIR / "my_images_after.png")
    save_cost_curve(d_ext, RESULTS_DIR / "cost_curve_extended.png")

    print("\n{:<35} {:>6} {:>8} {:>8}".format("image", "y", "before", "after"))
    for i, n in enumerate(names):
        print("{:<35} {:>6} {:>8} {:>8}".format(
            n, int(my_y[0, i]), int(pred_before[0, i]), int(pred_after[0, i])))

    print("\n{:<22} {:>10} {:>10}".format("", "базова", "розширена"))
    print("{:<22} {:>10.2f} {:>10.2f}".format("train accuracy, %", d["train_accuracy"], d_ext["train_accuracy"]))
    print("{:<22} {:>10.2f} {:>10.2f}".format("test accuracy, %", d["test_accuracy"], d_ext["test_accuracy"]))


# =============================================================================
# main
# =============================================================================

def parse_args():
    p = argparse.ArgumentParser(description="Логістична регресія: cat / non-cat")
    p.add_argument("--iters", type=int, default=2000, help="кількість ітерацій")
    p.add_argument("--lr", type=float, default=0.005, help="швидкість навчання")
    p.add_argument("--index", type=int, default=25, help="індекс прикладу для перегляду")
    p.add_argument("--my-images", type=str, default=None, help="каталог із cat/ та non-cat/")
    p.add_argument("--export", action="store_true", help="експортувати датасет у datasets/csv")
    p.add_argument("--no-study", action="store_true", help="пропустити дослідження learning rate")
    return p.parse_args()


def section(title):
    print("\n" + "=" * 70 + f"\n{title}\n" + "=" * 70)


def main():
    args = parse_args()
    RESULTS_DIR.mkdir(exist_ok=True)

    section("0. Самоперевірка функцій")
    self_tests()

    section("1. Завантаження та огляд даних")
    train_x_orig, train_y, test_x_orig, test_y, classes = load_dataset()

    m_train = train_x_orig.shape[0]
    m_test = test_x_orig.shape[0]
    num_px = train_x_orig.shape[1]

    print("Number of training examples: m_train = " + str(m_train))
    print("Number of testing examples: m_test = " + str(m_test))
    print("Height/Width of each image: num_px = " + str(num_px))
    print("Each image is of size: (" + str(num_px) + ", " + str(num_px) + ", 3)")
    print("train_set_x shape: " + str(train_x_orig.shape))
    print("train_set_y shape: " + str(train_y.shape))
    print("test_set_x shape: " + str(test_x_orig.shape))
    print("test_set_y shape: " + str(test_y.shape))

    idx = args.index
    print("y = " + str(train_y[:, idx]) + ", it's a '"
          + classes[np.squeeze(train_y[:, idx])].decode("utf-8") + "' picture.")
    save_example(train_x_orig, train_y, classes, idx, RESULTS_DIR / "example.png")

    section("2. Попередня обробка")
    train_x_flatten = flatten(train_x_orig)
    test_x_flatten = flatten(test_x_orig)
    assert np.all(train_x_flatten[0:10, 1] == [196, 192, 190, 193, 186, 182, 188, 179, 174, 213])
    assert np.all(test_x_flatten[0:10, 1] == [115, 110, 111, 137, 129, 129, 155, 146, 145, 159])

    print("train_set_x_flatten shape: " + str(train_x_flatten.shape))
    print("test_set_x_flatten shape: " + str(test_x_flatten.shape))

    if args.export:
        export_dataset(train_x_flatten, train_y, test_x_flatten, test_y, DATA_DIR / "csv")

    train_x = standardize(train_x_flatten)
    test_x = standardize(test_x_flatten)

    section(f"3. Навчання моделі (iters={args.iters}, lr={args.lr})")
    d = model(train_x, train_y, test_x, test_y,
              num_iterations=args.iters, learning_rate=args.lr, print_cost=True)
    save_cost_curve(d, RESULTS_DIR / "cost_curve.png")

    wrong = np.where(d["Y_prediction_test"][0] != test_y[0])[0]
    print(f"Помилково класифіковано тестових зображень: {len(wrong)} з {m_test}: {wrong.tolist()}")
    save_image_grid(test_x_orig[wrong], test_y[:, wrong], d["Y_prediction_test"][:, wrong],
                    classes, [f"test #{i}" for i in wrong], RESULTS_DIR / "misclassified.png")

    if not args.no_study:
        section("4. Дослідження вибору learning rate")
        learning_rate_study(train_x, train_y, test_x, test_y, RESULTS_DIR / "learning_rates.png")

    if args.my_images:
        section("5. Власні зображення")
        data = (train_x_orig, train_y, test_x_orig, test_y, classes, train_x, test_x)
        my_images_experiment(args.my_images, d, data, num_px, args)

    print(f"\nГрафіки збережено в: {RESULTS_DIR}")


if __name__ == "__main__":
    main()
