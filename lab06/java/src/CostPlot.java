import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Font;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.io.IOException;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import javax.imageio.ImageIO;

/** Графік кривої навчання засобами стандартної бібліотеки (java.awt + javax.imageio). */
public final class CostPlot {

    private CostPlot() { }

    public static void save(List<Double> costs, String title, Path file) throws IOException {
        System.setProperty("java.awt.headless", "true");
        int w = 900, h = 560, left = 90, right = 30, top = 60, bottom = 70;
        int pw = w - left - right, ph = h - top - bottom;

        double yMin = 0.0;
        double yMax = Math.ceil(costs.stream().mapToDouble(Double::doubleValue).max().orElse(1.0) * 10) / 10.0;
        int n = costs.size();
        double xMax = Math.max(1, n - 1);

        BufferedImage img = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        g.setColor(Color.WHITE);
        g.fillRect(0, 0, w, h);

        Font font = new Font(Font.SANS_SERIF, Font.PLAIN, 14);
        g.setFont(font);

        // сітка та підписи осі Y
        int yTicks = 7;
        for (int i = 0; i <= yTicks; i++) {
            double v = yMin + (yMax - yMin) * i / yTicks;
            int y = top + ph - (int) Math.round(ph * (v - yMin) / (yMax - yMin));
            g.setColor(new Color(225, 225, 225));
            g.drawLine(left, y, left + pw, y);
            g.setColor(Color.DARK_GRAY);
            String label = String.format(Locale.US, "%.2f", v);
            g.drawString(label, left - 10 - g.getFontMetrics().stringWidth(label), y + 5);
        }
        // сітка та підписи осі X (індекс точки = сотні ітерацій)
        int step = Math.max(1, (int) Math.ceil(n / 10.0));
        for (int i = 0; i < n; i += step) {
            int x = left + (int) Math.round(pw * i / xMax);
            g.setColor(new Color(225, 225, 225));
            g.drawLine(x, top, x, top + ph);
            g.setColor(Color.DARK_GRAY);
            String label = String.valueOf(i);
            g.drawString(label, x - g.getFontMetrics().stringWidth(label) / 2, top + ph + 22);
        }

        // осі
        g.setColor(Color.BLACK);
        g.drawRect(left, top, pw, ph);

        // крива
        g.setColor(new Color(31, 119, 180));
        g.setStroke(new BasicStroke(2.2f));
        int px = -1, py = -1;
        for (int i = 0; i < n; i++) {
            int x = left + (int) Math.round(pw * i / xMax);
            int y = top + ph - (int) Math.round(ph * (costs.get(i) - yMin) / (yMax - yMin));
            if (px >= 0) {
                g.drawLine(px, py, x, y);
            }
            g.fillOval(x - 3, y - 3, 6, 6);
            px = x;
            py = y;
        }

        // підписи
        g.setColor(Color.BLACK);
        g.setFont(font.deriveFont(Font.BOLD, 17f));
        g.drawString(title, left + (pw - g.getFontMetrics().stringWidth(title)) / 2, 35);
        g.setFont(font);
        String xl = "iterations (per hundreds)";
        g.drawString(xl, left + (pw - g.getFontMetrics().stringWidth(xl)) / 2, h - 20);
        g.rotate(-Math.PI / 2);
        g.drawString("cost", -(top + ph / 2) - 15, 30);
        g.dispose();

        ImageIO.write(img, "png", file.toFile());
    }
}
