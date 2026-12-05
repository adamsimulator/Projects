import tkinter as tk
from tkinter import messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import re

def parse_function(expr):
    """Parses text input into a callable function."""
    expr = expr.replace("^", "**")
    expr = re.sub(r"(\d)(x)", r"\1*\2", expr)

    # Add a helper for degrees conversion
    # We replace 'deg(x)' with '(x * np.pi / 180)' directly in the expression
    expr = expr.replace("deg(x)", "(x * np.pi / 180)")
    expr = expr.replace("deg(", "(np.pi/180)*")

    for fn in ("sin", "cos", "tan", "exp", "log", "sqrt"):
        pattern = rf"{fn}\s*\("
        expr = re.sub(pattern, f"np.{fn}(", expr)

    return eval(f"lambda x: ({expr})", {"np": np, "__builtins__": {}})

class FunctionPlotterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced Function Generator")

        # Input Section
        self.frame = tk.Frame(root)
        self.frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        tk.Label(self.frame, text="F(x):").pack(side=tk.LEFT)
        self.entry = tk.Entry(self.frame, width=20)
        self.entry.insert(0, "x^2")
        self.entry.pack(side=tk.LEFT, padx=5)

        tk.Label(self.frame, text="Domain (min, max):").pack(side=tk.LEFT)
        self.domain_entry = tk.Entry(self.frame, width=15)
        self.domain_entry.pack(side=tk.LEFT, padx=5)

        self.btn = tk.Button(self.frame, text="Plot", command=self.plot_function)
        self.btn.pack(side=tk.LEFT, padx=5)

        # Plot Area
        self.fig, self.ax = plt.subplots(figsize=(6, 5))
        self.canvas = FigureCanvasTkAgg(self.fig, master=root)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.press = None
        self.canvas.mpl_connect('scroll_event', self.on_scroll)
        self.canvas.mpl_connect('button_press_event', self.on_press)
        self.canvas.mpl_connect('button_release_event', self.on_release)
        self.canvas.mpl_connect('motion_notify_event', self.on_motion)

        # Track current state for dynamic re-plotting on zoom/pan
        self.current_expr = None
        self.current_domain = None

    def on_press(self, event):
        if event.inaxes != self.ax: return
        self.press = event.xdata, event.ydata

    def on_motion(self, event):
        if self.press is None or event.inaxes != self.ax: return
        dx = event.xdata - self.press[0]
        dy = event.ydata - self.press[1]
        self.ax.set_xlim(self.ax.get_xlim()[0] - dx, self.ax.get_xlim()[1] - dx)
        self.ax.set_ylim(self.ax.get_ylim()[0] - dy, self.ax.get_ylim()[1] - dy)
        self.press = event.xdata, event.ydata
        self.update_plot()

    def on_release(self, event):
        self.press = None

    def on_scroll(self, event):
        base_scale = 1.1
        scale_factor = 1/base_scale if event.button == 'up' else base_scale
        cur_xlim = self.ax.get_xlim()
        cur_ylim = self.ax.get_ylim()
        new_width = (cur_xlim[1] - cur_xlim[0]) * scale_factor
        new_height = (cur_ylim[1] - cur_ylim[0]) * scale_factor
        relx = (cur_xlim[1] - event.xdata) / (cur_xlim[1] - cur_xlim[0])
        rely = (cur_ylim[1] - event.ydata) / (cur_ylim[1] - cur_ylim[0])
        self.ax.set_xlim([event.xdata - new_width * (1 - relx), event.xdata + new_width * relx])
        self.ax.set_ylim([event.ydata - new_height * (1 - rely), event.ydata + new_height * rely])
        self.update_plot()

    def update_plot(self):
        """Redraw the function based on current view window."""
        if not self.current_expr: return

        # Get bounds based on current view, but respect domain if set
        xmin, xmax = self.ax.get_xlim()
        if self.current_domain:
            d_min, d_max = self.current_domain
            xmin = max(xmin, d_min)
            xmax = min(xmax, d_max)

        x = np.linspace(xmin, xmax, 1000)
        try:
            f = parse_function(self.current_expr)
            y = f(x)
            self.ax.lines[0].set_data(x, y)
            self.canvas.draw_idle()
        except: pass

    def plot_function(self):
        self.current_expr = self.entry.get()
        domain_text = self.domain_entry.get().strip()
        self.current_domain = None

        if domain_text:
            try:
                self.current_domain = [float(x) for x in domain_text.split(',')]
            except:
                messagebox.showerror("Error", "Domain must be 'min,max'")
                return

        try:
            f = parse_function(self.current_expr)
            # Initial view: either domain or default -10 to 10
            view_min, view_max = (self.current_domain[0], self.current_domain[1]) if self.current_domain else (-10, 10)
            x = np.linspace(view_min, view_max, 1000)
            y = f(x)

            self.ax.clear()
            self.ax.plot(x, y, label=self.current_expr)
            self.ax.axhline(0, color="black", linewidth=1.5)
            self.ax.axvline(0, color="black", linewidth=1.5)
            self.ax.grid(True, linestyle='--', alpha=0.6)
            self.ax.set_title(f"Function: {self.current_expr}")
            self.canvas.draw()
        except Exception as e:
            messagebox.showerror("Error", f"Could not plot: {e}")

    def on_closing(self):
        """Cleanly close the application."""
        plt.close('all')
        self.root.quit()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = FunctionPlotterApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
