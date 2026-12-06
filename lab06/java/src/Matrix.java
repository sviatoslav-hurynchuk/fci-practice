import java.util.function.DoubleUnaryOperator;

/**
 * Мінімальна лінійна алгебра замість NumPy (завдання 3.4, п. 3).
 * Щільна матриця rows x cols, дані зберігаються рядками (row-major) в одному масиві double[].
 */
public final class Matrix {
    public final int rows;
    public final int cols;
    public final double[] data;

    public Matrix(int rows, int cols) {
        this(rows, cols, new double[rows * cols]);
    }

    public Matrix(int rows, int cols, double[] data) {
        if (data.length != rows * cols) {
            throw new IllegalArgumentException("data length " + data.length + " != " + rows + "*" + cols);
        }
        this.rows = rows;
        this.cols = cols;
        this.data = data;
    }

    /** np.array([[...], [...]]) */
    public static Matrix of(double[][] values) {
        int r = values.length, c = values[0].length;
        Matrix m = new Matrix(r, c);
        for (int i = 0; i < r; i++) {
            System.arraycopy(values[i], 0, m.data, i * c, c);
        }
        return m;
    }

    /** np.zeros((rows, cols)) */
    public static Matrix zeros(int rows, int cols) {
        return new Matrix(rows, cols);
    }

    public double get(int i, int j) {
        return data[i * cols + j];
    }

    public void set(int i, int j, double v) {
        data[i * cols + j] = v;
    }

    public String shape() {
        return "(" + rows + ", " + cols + ")";
    }

    public Matrix copy() {
        return new Matrix(rows, cols, data.clone());
    }

    /** A.T */
    public Matrix transpose() {
        Matrix t = new Matrix(cols, rows);
        for (int i = 0; i < rows; i++) {
            for (int j = 0; j < cols; j++) {
                t.data[j * rows + i] = data[i * cols + j];
            }
        }
        return t;
    }

    /**
     * np.dot(A, B) — матричне множення (rows x k)·(k x cols).
     * Порядок циклів i-k-j: внутрішній цикл іде по сусідніх елементах пам'яті обох матриць.
     */
    public Matrix dot(Matrix b) {
        if (cols != b.rows) {
            throw new IllegalArgumentException("shapes " + shape() + " and " + b.shape() + " not aligned");
        }
        Matrix out = new Matrix(rows, b.cols);
        double[] o = out.data, bd = b.data;
        for (int i = 0; i < rows; i++) {
            int oRow = i * b.cols;
            for (int k = 0; k < cols; k++) {
                double aik = data[i * cols + k];
                int bRow = k * b.cols;
                for (int j = 0; j < b.cols; j++) {
                    o[oRow + j] += aik * bd[bRow + j];
                }
            }
        }
        return out;
    }

    /** A + s (broadcasting скаляра) */
    public Matrix add(double s) {
        Matrix out = new Matrix(rows, cols);
        for (int i = 0; i < data.length; i++) {
            out.data[i] = data[i] + s;
        }
        return out;
    }

    /** A - B (поелементно, однакові форми) */
    public Matrix sub(Matrix b) {
        requireSameShape(b);
        Matrix out = new Matrix(rows, cols);
        for (int i = 0; i < data.length; i++) {
            out.data[i] = data[i] - b.data[i];
        }
        return out;
    }

    /** s - A (наприклад 1 - Y) */
    public Matrix rsub(double s) {
        Matrix out = new Matrix(rows, cols);
        for (int i = 0; i < data.length; i++) {
            out.data[i] = s - data[i];
        }
        return out;
    }

    /** A * s */
    public Matrix mul(double s) {
        Matrix out = new Matrix(rows, cols);
        for (int i = 0; i < data.length; i++) {
            out.data[i] = data[i] * s;
        }
        return out;
    }

    /** A / s */
    public Matrix div(double s) {
        Matrix out = new Matrix(rows, cols);
        for (int i = 0; i < data.length; i++) {
            out.data[i] = data[i] / s;
        }
        return out;
    }

    /** f(A) поелементно — аналог universal-функцій NumPy (np.exp, np.log ...) */
    public Matrix map(DoubleUnaryOperator f) {
        Matrix out = new Matrix(rows, cols);
        for (int i = 0; i < data.length; i++) {
            out.data[i] = f.applyAsDouble(data[i]);
        }
        return out;
    }

    /** np.clip(A, lo, hi) */
    public Matrix clip(double lo, double hi) {
        return map(v -> Math.max(lo, Math.min(hi, v)));
    }

    /** np.sum(A) */
    public double sum() {
        double s = 0.0;
        for (double v : data) {
            s += v;
        }
        return s;
    }

    /** np.mean(A) */
    public double mean() {
        return sum() / data.length;
    }

    /** w.reshape(rows, cols) */
    public Matrix reshape(int newRows, int newCols) {
        return new Matrix(newRows, newCols, data.clone());
    }

    /** np.squeeze для матриці (1, 1) */
    public double scalar() {
        if (data.length != 1) {
            throw new IllegalStateException("not a 1x1 matrix: " + shape());
        }
        return data[0];
    }

    private void requireSameShape(Matrix b) {
        if (rows != b.rows || cols != b.cols) {
            throw new IllegalArgumentException("shape mismatch " + shape() + " vs " + b.shape());
        }
    }
}
