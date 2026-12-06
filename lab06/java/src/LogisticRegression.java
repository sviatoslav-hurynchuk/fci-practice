import java.io.BufferedReader;
import java.io.IOException;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Лабораторна робота №6, завдання 3.4: логістична регресія (cat / non-cat) на Java
 * без бібліотек машинного навчання. Лінійна алгебра — власний клас {@link Matrix}.
 *
 * Номери формул (ф. N) відповідають методичним вказівкам.
 *
 * Запуск (з каталогу lab06/java):
 *   javac -encoding UTF-8 -d out src/*.java
 *   java -cp out LogisticRegression --data ../datasets/csv --iters 2000 --lr 0.005
 */
public final class LogisticRegression {

    static final double EPS = 1e-15;

    // =========================================================================================
    // Результати функцій (аналог кортежів / словників Python)
    // =========================================================================================

    /** propagate(): grads = {"dw", "db"} та cost */
    record Propagation(Matrix dw, double db, double cost) { }

    /** optimize(): params = {"w", "b"}, grads = {"dw", "db"}, costs */
    record Optimization(Matrix w, double b, Matrix dw, double db, List<Double> costs) { }

    /** model(): словник d */
    record ModelResult(List<Double> costs, Matrix yPredictionTest, Matrix yPredictionTrain,
                       Matrix w, double b, double learningRate, int numIterations,
                       double trainAccuracy, double testAccuracy) { }

    // =========================================================================================
    // Будівельні блоки моделі
    // =========================================================================================

    /** σ(z) = 1 / (1 + e^(−z)), поелементно (ф. 4, 11) */
    static Matrix sigmoid(Matrix z) {
        return z.map(v -> 1.0 / (1.0 + Math.exp(-v)));
    }

    /** w = 0 (dim, 1), b = 0.0 */
    static Matrix initializeWithZeros(int dim) {
        return Matrix.zeros(dim, 1);
    }

    /** Пряме та зворотне поширення (ф. 10–14). */
    static Propagation propagate(Matrix w, double b, Matrix X, Matrix Y) {
        int m = X.cols;

        // Пряме поширення: A = σ(wᵀX + b) (ф. 10, 11)
        Matrix A = sigmoid(w.transpose().dot(X).add(b)).clip(EPS, 1 - EPS);

        // Вартість: J = −(Y·log(A)ᵀ + (1−Y)·log(1−A)ᵀ) / m (ф. 12)
        double cost = -(Y.dot(A.map(Math::log).transpose()).scalar()
                + Y.rsub(1.0).dot(A.rsub(1.0).map(Math::log).transpose()).scalar()) / m;

        // Зворотне поширення: dw = X(A−Y)ᵀ / m, db = Σ(a−y) / m (ф. 13, 14)
        Matrix AminusY = A.sub(Y);
        Matrix dw = X.dot(AminusY.transpose()).div(m);
        double db = AminusY.sum() / m;
        return new Propagation(dw, db, cost);
    }

    /** Градієнтний спуск (ф. 15). */
    static Optimization optimize(Matrix w, double b, Matrix X, Matrix Y, int numIterations,
                                 double learningRate, boolean printCost) {
        w = w.copy();                                     // copy.deepcopy(w)
        List<Double> costs = new ArrayList<>();
        Matrix dw = null;
        double db = 0.0;

        for (int i = 0; i < numIterations; i++) {
            Propagation p = propagate(w, b, X, Y);
            dw = p.dw();
            db = p.db();

            w = w.sub(dw.mul(learningRate));
            b = b - learningRate * db;

            if (i % 100 == 0) {
                costs.add(p.cost());
                if (printCost) {
                    System.out.printf(Locale.US, "Cost after iteration %d: %f%n", i, p.cost());
                }
            }
        }
        return new Optimization(w, b, dw, db, costs);
    }

    /** Прогноз класу з порогом 0.5 (ф. 10, 11, 16). */
    static Matrix predict(Matrix w, double b, Matrix X) {
        w = w.reshape(X.rows, 1);
        Matrix A = sigmoid(w.transpose().dot(X).add(b));
        return A.map(a -> a > 0.5 ? 1.0 : 0.0);
    }

    /** Точність у відсотках (ф. 17). */
    static double accuracy(Matrix yPred, Matrix y) {
        return 100 - yPred.sub(y).map(Math::abs).mean() * 100;
    }

    /** Повний цикл: ініціалізація → навчання → прогноз. */
    static ModelResult model(Matrix xTrain, Matrix yTrain, Matrix xTest, Matrix yTest,
                             int numIterations, double learningRate, boolean printCost) {
        Matrix w = initializeWithZeros(xTrain.rows);
        double b = 0.0;

        Optimization o = optimize(w, b, xTrain, yTrain, numIterations, learningRate, printCost);
        w = o.w();
        b = o.b();

        Matrix yPredictionTest = predict(w, b, xTest);
        Matrix yPredictionTrain = predict(w, b, xTrain);

        double trainAcc = accuracy(yPredictionTrain, yTrain);
        double testAcc = accuracy(yPredictionTest, yTest);
        if (printCost) {
            System.out.println("train accuracy: " + trainAcc + " %");
            System.out.println("test accuracy: " + testAcc + " %");
        }
        return new ModelResult(o.costs(), yPredictionTest, yPredictionTrain, w, b,
                learningRate, numIterations, trainAcc, testAcc);
    }

    // =========================================================================================
    // Самоперевірка (ті самі еталонні значення, що й self_tests() у Python)
    // =========================================================================================

    /** np.isclose: |a − b| ≤ atol + rtol·|b| */
    static boolean isClose(double a, double b) {
        return Math.abs(a - b) <= 1e-8 + 1e-5 * Math.abs(b);
    }

    static boolean allClose(Matrix a, double[][] expected) {
        if (a.rows != expected.length || a.cols != expected[0].length) {
            return false;
        }
        for (int i = 0; i < a.rows; i++) {
            for (int j = 0; j < a.cols; j++) {
                if (!isClose(a.get(i, j), expected[i][j])) {
                    return false;
                }
            }
        }
        return true;
    }

    static void check(boolean condition, String name) {
        if (!condition) {
            throw new AssertionError("Self-test failed: " + name);
        }
        System.out.println("  [OK] " + name);
    }

    static void selfTests() {
        Matrix s = sigmoid(Matrix.of(new double[][]{{0, 2}}));
        check(allClose(s, new double[][]{{0.5, 0.88079708}}), "sigmoid([0, 2]) = [0.5, 0.88079708]");

        Matrix w0 = initializeWithZeros(2);
        check(w0.rows == 2 && w0.cols == 1 && w0.sum() == 0.0, "initialize_with_zeros(2): shape (2, 1), all zeros");

        Matrix w = Matrix.of(new double[][]{{1.}, {2.}});
        double b = 1.5;
        Matrix X = Matrix.of(new double[][]{{1., -2., -1.}, {3., 0.5, -3.2}});
        Matrix Y = Matrix.of(new double[][]{{1, 1, 0}});

        Propagation p = propagate(w, b, X, Y);
        check(p.dw().rows == 2 && p.dw().cols == 1, "propagate: dw shape (2, 1)");
        check(allClose(p.dw(), new double[][]{{0.25071532}, {-0.06604096}}),
                "propagate: dw = [[0.25071532], [-0.06604096]]");
        check(isClose(p.db(), -0.1250040450043965), "propagate: db = -0.1250040450043965");
        check(isClose(p.cost(), 0.15900537707692405), "propagate: cost = 0.15900537707692405");

        Optimization o = optimize(w, b, X, Y, 100, 0.009, false);
        check(allClose(o.w(), new double[][]{{0.80956046}, {2.0508202}}),
                "optimize: w = [[0.80956046], [2.0508202]]");
        check(isClose(o.b(), 1.5948713189708588), "optimize: b = 1.5948713189708588");
        check(allClose(o.dw(), new double[][]{{0.17860505}, {-0.04840656}}),
                "optimize: dw = [[0.17860505], [-0.04840656]]");
        check(isClose(o.db(), -0.08888460336847771), "optimize: db = -0.08888460336847771");
        check(o.costs().size() == 1 && isClose(o.costs().get(0), 0.15900538), "optimize: costs = [0.15900538]");
        check(w.get(0, 0) == 1.0 && w.get(1, 0) == 2.0, "optimize: input w not modified (deepcopy)");

        Matrix wp = Matrix.of(new double[][]{{0.1124579}, {0.23106775}});
        Matrix Xp = Matrix.of(new double[][]{{1., -1.1, -3.2}, {1.2, 2., 0.1}});
        check(allClose(predict(wp, -0.3, Xp), new double[][]{{1., 1., 0.}}), "predict = [[1, 1, 0]]");

        System.out.println("All tests passed!");
    }

    // =========================================================================================
    // Дані: CSV, експортовані `python logistic_regression.py --export`
    // =========================================================================================

    /** train_x.csv: рядок = одне зображення (12288 чисел). Повертає X форми (n_x, m) — стовпець = зображення. */
    static Matrix loadX(Path path) throws IOException {
        List<double[]> rows = new ArrayList<>();
        try (BufferedReader r = Files.newBufferedReader(path, StandardCharsets.US_ASCII)) {
            String line;
            while ((line = r.readLine()) != null) {
                if (line.isBlank()) {
                    continue;
                }
                String[] parts = line.split(",");
                double[] v = new double[parts.length];
                for (int i = 0; i < parts.length; i++) {
                    v[i] = Integer.parseInt(parts[i].trim());
                }
                rows.add(v);
            }
        }
        int m = rows.size(), nx = rows.get(0).length;
        Matrix examplesByRow = new Matrix(m, nx);
        for (int i = 0; i < m; i++) {
            System.arraycopy(rows.get(i), 0, examplesByRow.data, i * nx, nx);
        }
        return examplesByRow.transpose();                      // (m, n_x) -> (n_x, m), ф. (1)
    }

    /** train_y.csv: по одній мітці в рядку. Повертає Y форми (1, m). */
    static Matrix loadY(Path path) throws IOException {
        List<String> lines = Files.readAllLines(path, StandardCharsets.US_ASCII);
        List<Double> v = new ArrayList<>();
        for (String l : lines) {
            if (!l.isBlank()) {
                v.add(Double.parseDouble(l.trim()));
            }
        }
        Matrix y = new Matrix(1, v.size());
        for (int i = 0; i < v.size(); i++) {
            y.data[i] = v.get(i);
        }
        return y;
    }

    // =========================================================================================
    // main
    // =========================================================================================

    static void section(String title) {
        String bar = "=".repeat(70);
        System.out.println("\n" + bar + "\n" + title + "\n" + bar);
    }

    public static void main(String[] args) throws IOException {
        Path dataDir = Paths.get("../datasets/csv");
        Path outDir = Paths.get("results");
        int iters = 2000;
        double lr = 0.005;
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--data" -> dataDir = Paths.get(args[++i]);
                case "--out" -> outDir = Paths.get(args[++i]);
                case "--iters" -> iters = Integer.parseInt(args[++i]);
                case "--lr" -> lr = Double.parseDouble(args[++i]);
                default -> throw new IllegalArgumentException("unknown option " + args[i]);
            }
        }
        Files.createDirectories(outDir);

        section("0. Self-tests (Java " + System.getProperty("java.version") + ")");
        selfTests();

        section("1. Loading CSV from " + dataDir);
        long t0 = System.nanoTime();
        Matrix trainXRaw = loadX(dataDir.resolve("train_x.csv"));
        Matrix trainY = loadY(dataDir.resolve("train_y.csv"));
        Matrix testXRaw = loadX(dataDir.resolve("test_x.csv"));
        Matrix testY = loadY(dataDir.resolve("test_y.csv"));
        double loadSec = (System.nanoTime() - t0) / 1e9;
        System.out.println("train_x shape: " + trainXRaw.shape() + ", train_y shape: " + trainY.shape());
        System.out.println("test_x shape:  " + testXRaw.shape() + ", test_y shape:  " + testY.shape());
        System.out.printf(Locale.US, "CSV load time: %.3f s%n", loadSec);

        // Та сама перевірка порядку розгортання, що й у Python (п. 2.3.2)
        int[] ref = {196, 192, 190, 193, 186, 182, 188, 179, 174, 213};
        for (int k = 0; k < ref.length; k++) {
            if (trainXRaw.get(k, 1) != ref[k]) {
                throw new AssertionError("flatten order mismatch at pixel " + k);
            }
        }
        System.out.println("First 10 pixels of image #1 match the reference: OK");

        Matrix trainX = trainXRaw.div(255.);                   // ф. (2)
        Matrix testX = testXRaw.div(255.);

        section(String.format(Locale.US, "3. Training (iters=%d, lr=%s)", iters, lr));
        long t1 = System.nanoTime();
        ModelResult d = model(trainX, trainY, testX, testY, iters, lr, true);
        double trainSec = (System.nanoTime() - t1) / 1e9;
        System.out.printf(Locale.US, "Training time (model): %.3f s%n", trainSec);

        Path costsCsv = outDir.resolve("costs_java.csv");
        try (PrintWriter pw = new PrintWriter(Files.newBufferedWriter(costsCsv, StandardCharsets.UTF_8))) {
            pw.println("iteration,cost");
            for (int i = 0; i < d.costs().size(); i++) {
                pw.printf(Locale.US, "%d,%.12f%n", i * 100, d.costs().get(i));
            }
        }
        Path plot = outDir.resolve("cost_curve_java.png");
        CostPlot.save(d.costs(), "Java: learning rate = " + lr, plot);

        Path summary = outDir.resolve("summary_java.txt");
        try (PrintWriter pw = new PrintWriter(Files.newBufferedWriter(summary, StandardCharsets.UTF_8))) {
            pw.printf(Locale.US, "java_version=%s%niters=%d%nlr=%s%ntrain_accuracy=%s%ntest_accuracy=%s%n"
                            + "load_seconds=%.3f%ntrain_seconds=%.3f%n",
                    System.getProperty("java.version"), iters, lr, d.trainAccuracy(), d.testAccuracy(),
                    loadSec, trainSec);
        }
        System.out.println("\nSaved: " + costsCsv + ", " + plot + ", " + summary);
    }
}
